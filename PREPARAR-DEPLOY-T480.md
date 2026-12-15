# Checklist para publicar no T480 com GitHub Actions e Docker

Este repositório está preparado para compilar a API Python e o frontend React no GitHub Actions e, após push na branch `main`, reconstruir e reiniciar os containers no T480. O GitHub conecta ao servidor por um **runner self-hosted** instalado nele. As credenciais Firebase e Steam ficam no T480, fora do Git; não precisam ser enviadas ao GitHub.

> **Importante sobre acesso externo:** as rotas de dados agora exigem Firebase ID token e validação do UID; a listagem global de usuários exige a custom claim `admin: true`. Publique e confira essa revisão no T480 antes de confiar na proteção. Faça a revisão dos testes e configure HTTPS/firewall antes de encaminhar portas para a internet. Use inicialmente em uma rede privada controlada.

## O que já foi preparado

- `docker-compose.yml` sobe `api` e `frontend`; só o frontend publica uma porta no host. Nginx entrega a SPA e encaminha `/api/...` ao FastAPI na rede Docker.
- `Frontend/Dockerfile` instala dependências com `npm ci`, gera o build React e serve os arquivos por Nginx.
- `.github/workflows/pipeline.yml` instala dependências Python, executa os testes backend, verifica sintaxe Python e compila o React em runner hospedado pelo GitHub. Em push para `main`, só faz deploy no runner do T480 se essas etapas passarem.
- As credenciais Firebase são montadas como secret Docker e não são copiadas para a imagem.
- `.gitignore` e `.dockerignore` excluem `.env`, chaves JSON, node_modules, builds e logs Firebase.
- Workflows antigos que publicavam no Firebase Hosting/Render foram substituídos para evitar deploy para o destino anterior.

## 1. O que você precisa ter

- Acesso de administrador ao repositório GitHub para registrar um runner e controlar Actions.
- Acesso ao T480, com Linux 64-bit recomendado, conectado à rede onde a aplicação ficará disponível.
- Docker Engine e Docker Compose v2 no T480. O Compose deste projeto usa `env_file.required`, que requer Compose v2.24.0 ou mais recente.
- Acesso ao projeto Firebase usado anteriormente.
- Chave Steam Web API.
- Credencial JSON de uma conta de serviço Firebase com acesso ao Authentication e Firestore.

## 2. Preparar credenciais no T480

No T480, crie uma pasta de configuração fora do clone do Git:

```bash
sudo install -d -m 700 /etc/gametrack
```

Crie `/etc/gametrack/backend.env` com este conteúdo e substitua os valores localmente:

```dotenv
FIREBASE_WEB_API_KEY=COLE_A_CHAVE_WEB_DO_FIREBASE
STEAM_API_KEY=COLE_A_CHAVE_DA_STEAM
```

Proteja o arquivo:

```bash
sudo chmod 600 /etc/gametrack/backend.env
```

### Obter a Firebase Web API Key

1. Abra [Firebase Console](https://console.firebase.google.com/) e selecione o projeto antigo.
2. Vá a **Configurações do projeto → Geral → Seus apps**.
3. Selecione o app Web existente. Se não existir, registre um app Web no projeto.
4. Copie `apiKey` da configuração do app e coloque como `FIREBASE_WEB_API_KEY` no arquivo acima.

Essa chave é usada pelo backend no login com Firebase Identity Toolkit. Não é a chave administrativa do Firestore.

### Obter a Steam Web API Key

Use a chave que você já possui ou gere uma em [Steam Web API Key](https://steamcommunity.com/dev/apikey). Coloque no `STEAM_API_KEY`. Não publique essa chave em commits, imagens ou logs.

### Obter a credencial administrativa Firebase

1. No Firebase Console, abra **Configurações do projeto → Contas de serviço**.
2. Gere uma chave privada JSON para uma conta de serviço que tenha permissões necessárias para Firebase Authentication e Cloud Firestore.
3. Copie o JSON diretamente ao T480 como `/etc/gametrack/firebase-admin.json` (não o envie pelo chat nem o comite).
4. Restrinja leitura ao usuário que executará Docker:

```bash
sudo chown USUARIO_DO_RUNNER:USUARIO_DO_RUNNER /etc/gametrack/firebase-admin.json
sudo chmod 600 /etc/gametrack/firebase-admin.json
```

Substitua `USUARIO_DO_RUNNER` pelo usuário Linux que instalará o runner. O serviço Firebase Admin atual exige esse arquivo. Não use esta chave como secret do GitHub: o container recebe o arquivo como secret local do Compose.

### Habilitar serviços Firebase

No mesmo projeto, confirme:

- Authentication com provedor **E-mail/senha** habilitado.
- Firestore criado e acessível pela conta de serviço.
- Contas antigas dos usuários ainda presentes no Firebase Authentication e seus documentos correspondentes no Firestore.

## 3. Instalar e preparar Docker no T480

Instale Docker Engine e o plugin Compose v2 seguindo a documentação da distribuição Linux. Confirme:

```bash
docker --version
docker compose version
```

O Compose precisa ser pelo menos 2.24.0. O usuário que executa o runner precisa executar comandos `docker` sem prompt interativo. Adicione esse usuário ao grupo Docker conforme a documentação da distribuição e reinicie a sessão/serviço do runner depois. Acesso ao socket Docker equivale, na prática, a alto privilégio no host; use um usuário dedicado e proteja a conta GitHub.

O serviço será publicado na porta `8080` do T480. Para escolher outra porta, ajuste `GAMETRACK_HTTP_PORT` no workflow.

## 4. Instalar o GitHub Actions runner no T480

1. No GitHub, abra o repositório **Settings → Actions → Runners → New self-hosted runner**.
2. Selecione Linux e x64 (se o T480 estiver com outro sistema/arquitetura, ajuste também `runs-on` em `.github/workflows/pipeline.yml`).
3. Siga os comandos apresentados pelo GitHub para baixar e configurar o runner no próprio T480.
4. Mantenha os labels padrão `self-hosted`, `linux` e `x64`. O workflow usa esses três labels.
5. Instale o runner como serviço usando os comandos sugeridos pelo GitHub (`svc.sh install` e `svc.sh start`) para que continue ativo após reinicialização.
6. Confirme em **Settings → Actions → Runners** que aparece como `Idle` e online.

O runner deve executar como o mesmo `USUARIO_DO_RUNNER` com permissão de leitura nos dois arquivos de `/etc/gametrack` e acesso ao Docker.

## 5. Enviar as alterações e fazer o primeiro deploy

Faça commit e push para `main`. O pipeline executa build no GitHub e depois agenda o job de deploy no T480. O workflow executa:

```bash
docker compose --project-name gametrack up -d --build --remove-orphans
```

Após o job concluir, abra:

```text
http://IP_DO_T480:8080
```

Para descobrir o IP do servidor na rede local, use `hostname -I` no Linux do T480. O serviço pode demorar um pouco na primeira compilação das imagens.

## 6. Atualizações futuras e diagnóstico

Cada push em `main` refaz o build e atualiza os containers. A persistência `gametrack_models` mantém os modelos da IA entre recriações de container. Firestore continua sendo o banco remoto.

Comandos úteis no T480 (executar na pasta clonada pelo runner ou ajustar o nome do projeto):

```bash
docker compose --project-name gametrack ps
docker compose --project-name gametrack logs -f api
docker compose --project-name gametrack logs -f frontend
```

O endpoint `/` do backend serve health check. Se o frontend abrir, mas login/biblioteca falhar, confira logs da API e confirme os três itens: `backend.env`, credencial Firebase montada e serviços Authentication/Firestore ativos. Não copie chaves para issues, logs públicos ou mensagens.

## O que não configurar no GitHub

Para este destino self-hosted, **não é necessário guardar** `FIREBASE_WEB_API_KEY`, `STEAM_API_KEY` ou o JSON administrativo em GitHub Secrets. Eles residem em `/etc/gametrack` no T480. O runner recebe somente os arquivos locais ao iniciar Compose.

O workflow não publica uma URL pública nem configura DNS, HTTPS ou port forwarding. Para acesso fora da rede local será preciso decidir um domínio/túnel/reverse proxy, revisar a autorização e configurar HTTPS/firewall.

