# Publicar frontend no Firebase Hosting e backend no Cloud Run

Este roteiro publica a SPA React no Firebase Hosting e a API Docker FastAPI no Cloud Run, usando o mesmo projeto Firebase para Authentication e Firestore. O Hosting publica arquivos estáticos; o Cloud Run mantém o container HTTP da API. O Firebase recomenda `firebase init hosting` e `firebase deploy --only hosting` para publicar sites estáticos, e o Cloud Run aceita imagens Docker com URL HTTPS gerenciada. Consulte [Firebase Hosting quickstart](https://firebase.google.com/docs/hosting/quickstart) e [Cloud Run deploy](https://cloud.google.com/run/docs/deploying).

## 1. Recuperar o projeto Firebase

Na máquina nova, instale Node.js/npm, Python/Docker e as CLIs:

```bash
npm install -g firebase-tools
firebase login
```

Entre no diretório do projeto e identifique o projeto antigo no console Firebase. Se o alias local não existir, associe-o:

```bash
firebase projects:list
firebase use --add
```

Escolha o projeto Firebase antigo e salve o alias, por exemplo `default`. `firebase.json` já aponta o Hosting para `Frontend/build`, mas o `firebase.json` atual está dentro de `Frontend/`; usar a CLI a partir dessa pasta é a forma mais direta.

Confirme no console Firebase que **Authentication > Sign-in method > Email/Password** está habilitado, que o Firestore já existe e que o domínio Hosting está autorizado em Authentication > Settings > Authorized domains. Se o projeto antigo foi removido ou perdeu configuração, reative/crie os serviços antes de publicar.

## 2. Preparar o backend para Cloud Run

O container atual inicia Uvicorn na porta 8000, que pode ser configurada como porta do container no Cloud Run. O `database.py` atual espera `FIREBASE_CREDENTIALS_PATH` apontando para uma chave JSON. Para começar com o código atual, armazene a chave de serviço como secret e monte-a no container; não copie a chave para o repositório nem para a imagem.

No Firebase Console > Project settings > Service accounts, gere ou reutilize uma chave de conta de serviço com acesso ao Firebase Authentication e Firestore. Trate o arquivo como credencial altamente sensível. A documentação Firebase recomenda ADC em ambientes Google, mas o código deste projeto chama `credentials.Certificate(path)`, portanto precisa receber o caminho de um arquivo. Uma evolução melhor é alterar `database.py` para usar ADC no Cloud Run e atribuir uma service account de runtime com permissões mínimas. Consulte [Firebase Admin SDK setup](https://firebase.google.com/docs/admin/setup).

Configure os secrets no Google Cloud Secret Manager:

- JSON da conta de serviço (exemplo de secret `firebase-service-account`).
- Chave Steam (`steam-api-key`).
- Chave Web Firebase (`firebase-web-api-key`). Essa chave identifica a aplicação Web Firebase; não substitui regras de autorização, mas deve ser configurada corretamente.

Ao configurar Cloud Run, monte o secret JSON como arquivo, por exemplo `/secrets/firebase.json`, e defina `FIREBASE_CREDENTIALS_PATH=/secrets/firebase.json`. Defina `STEAM_API_KEY` e `FIREBASE_WEB_API_KEY` por secrets também. Garanta que a identidade de execução do serviço possa ler os secrets e acessar Firestore e Firebase Authentication.

> O `docker-compose.yml` só serve para execução local e exige `backend/.env`. Para Cloud Run, publique o Dockerfile do backend; não publique `.env` ou credenciais na imagem.

## 3. Criar e publicar o serviço Cloud Run

Ative Cloud Run, Artifact Registry e Cloud Build no projeto Google Cloud associado ao Firebase e configure faturamento se o Google Cloud exigir. Instale/atualize Google Cloud CLI e autentique:

```bash
gcloud auth login
gcloud config set project ID_DO_PROJETO
gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com secretmanager.googleapis.com
```

Faça deploy do backend a partir de `backend/` (Cloud Build constrói o Dockerfile e Cloud Run cria o serviço):

```bash
gcloud run deploy gametrack-api \
  --source . \
  --region southamerica-east1 \
  --port 8000 \
  --allow-unauthenticated
```

O acesso público no nível Cloud Run permite que o navegador alcance a API; isso **não autentica o usuário da aplicação**. As rotas de dados precisam validar Firebase ID token e conferir o UID em cada request. No estado atual há rotas privadas sem essa validação (veja [limitações](limitations.md)); corrija antes de expor dados reais.

Na página Cloud Run do serviço, configure secrets como variáveis/arquivo conforme acima e ajuste recursos/escala. Copie a URL HTTPS gerada, por exemplo `https://gametrack-api-....run.app`.

## 4. Configurar CORS e URL da API

O backend mantém uma lista fixa de origens em `backend/app/main.py`, incluindo `https://gametrack-web.web.app` e `https://gametrack-web.firebaseapp.com`. Confirme que esses são os domínios do projeto antigo. Se o domínio for diferente, adicione a origem exata (protocolo e host) e publique uma nova revisão Cloud Run. Não use `*` com credenciais.

Crie `Frontend/.env.production.local` (não precisa conter credenciais privadas):

```dotenv
REACT_APP_API_URL=https://URL_DO_CLOUD_RUN.run.app/api
```

O React substitui essa variável durante o build; mudar a variável no Hosting depois não altera os arquivos já construídos.

## 5. Build e deploy do Firebase Hosting

```bash
cd Frontend
npm ci
npm run build
firebase use ID_DO_PROJETO
firebase deploy --only hosting
```

O `Frontend/firebase.json` já usa `build` como diretório público e reescreve rotas SPA para `index.html`. Abra a URL `*.web.app`, faça login e confira biblioteca, perfil e chamadas de API no navegador. Se houver erro CORS, compare a origem efetiva do site com `allow_origins` do FastAPI e publique a revisão do backend com a origem correta.

## 6. Conferência pós-deploy

- `https://URL_DO_CLOUD_RUN.run.app/` responde com a mensagem da API.
- `https://URL_DO_CLOUD_RUN.run.app/docs` abre Swagger (pode ser desabilitado depois).
- Hosting carrega diretamente páginas SPA e recarrega rotas como `/login`.
- O login retorna tokens, e requests autenticados incluem `Authorization: Bearer ...`.
- Um usuário acessa somente documentos vinculados ao próprio UID, verificado pelo backend.
- Firestore e Authentication estão no projeto esperado, não em um projeto antigo diferente.
- Logs do Cloud Run não mostram chaves, tokens ou conteúdo sensível.
- Teste cadastro/login e sincronização com uma conta Steam pública antes de compartilhar.

## Observações de operação

Cloud Run pode reduzir a zero instâncias sem tráfego; a primeira chamada pode demorar. `BackgroundTasks` continua no processo da requisição/instância e não é uma fila durável para bibliotecas grandes; acompanhe os logs e considere Cloud Tasks/Cloud Run Jobs se a sincronização precisar de confiabilidade. Modelos joblib gravados no filesystem local não devem ser considerados armazenamento persistente entre instâncias/revisões.

Para restaurar a versão anterior do frontend, Firebase Hosting oferece rollback no console. Para API, Cloud Run mantém revisões e permite redirecionar tráfego para uma revisão anterior.
