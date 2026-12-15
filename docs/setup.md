# Instalação e configuração

## Pré-requisitos

- Python compatível com o backend (o Dockerfile usa Python 3.10).
- Node.js e npm para o frontend (a versão não está fixada no repositório).
- Projeto Firebase com Authentication e Firestore configurados.
- Credencial de conta de serviço para Firebase Admin.
- Chave Steam Web API.
- Docker Compose, opcional.

## Variáveis do backend

`backend/app/config.py` usa Pydantic Settings com `.env` relativo ao diretório de execução do backend.

| Variável | Obrigatória para | Valor/padrão no código |
| --- | --- | --- |
| `FIREBASE_CREDENTIALS_PATH` | Inicialização Firestore/Admin | `firebase-credentials.json` |
| `FIREBASE_WEB_API_KEY` | Login via Identity Toolkit | Vazio por padrão |
| `STEAM_API_KEY` | Validar Steam ID, sincronizar e consultar conquistas | Vazio por padrão |

Exemplo de `backend/.env` (não inclua credenciais reais em controle de versão):

```dotenv
FIREBASE_CREDENTIALS_PATH=firebase-credentials.json
FIREBASE_WEB_API_KEY=chave_web_do_firebase
STEAM_API_KEY=chave_web_api_steam
```

Coloque a credencial JSON da conta de serviço no caminho indicado pela variável. Dentro do container, o diretório de trabalho é `/app`; portanto, um caminho relativo é interpretado a partir desse diretório. O `.env` e o arquivo de credenciais não devem ser publicados.

## Execução manual

### API

```bash
cd backend
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

A API fica em `http://localhost:8000`. A documentação interativa fica em `/docs`.

### Interface

```bash
cd Frontend
npm install
npm start
```

O CRA inicia normalmente em `http://localhost:3000`. Para apontar a interface a outra API, defina `REACT_APP_API_URL`, por exemplo `REACT_APP_API_URL=https://api.exemplo.com/api`. Sem essa variável, o endereço padrão é `http://localhost:8000/api`.

## Execução via Docker Compose

Na raiz, com `backend/.env` e `backend/firebase-credentials.json` presentes:

```bash
docker compose up --build
```

O Compose constrói e executa a API e o frontend. O frontend fica disponível em `http://localhost:8080` por padrão e o Nginx encaminha `/api` para a API na rede privada do Compose. A API não publica sua porta diretamente no host. O Compose monta o JSON Firebase como secret e persiste artefatos do modelo em volume Docker. Para instruções do servidor T480 e do runner de deploy, consulte [`PREPARAR-DEPLOY-T480.md`](../PREPARAR-DEPLOY-T480.md).

## Build e hospedagem do frontend

`Frontend/firebase.json` define Hosting para publicar a pasta `build` e reescrever caminhos para `index.html` (necessário para rotas SPA). Build local:

```bash
cd Frontend
npm run build
```

O repositório não contém configuração de deploy automatizado nem configuração de rewrite/proxy da API para produção. CORS no backend aceita localhost:3000 e dois domínios Firebase específicos definidos em `app/main.py`; ao usar outro domínio, será necessário ajustar a lista de origens.

## Testes existentes

Os testes do backend estão em `backend/app/tests/` e usam pytest/FastAPI TestClient. Parte dos testes de autenticação simula a resposta do Firebase; execute-os a partir de `backend/`:

```bash
pytest
```

O workflow do GitHub instala `backend/requirements.txt`, executa `pytest`, compila o Python e constrói o frontend antes de liberar o deploy no T480. O `package.json` do frontend também declara o script CRA `npm test`; não há suíte própria do frontend no momento.
