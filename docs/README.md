# Documentação do GameTrack

O GameTrack é uma aplicação web para organizar uma biblioteca de jogos Steam, acompanhar metas pessoais e obter recomendações de jogos. Esta documentação descreve a implementação encontrada no repositório; quando o comportamento do código diverge da descrição do produto, a diferença é indicada.

## Navegação

- [Visão geral e arquitetura](architecture.md)
- [Instalação e configuração](setup.md)
- [Publicação: Firebase Hosting e Cloud Run](deployment.md)
- [Publicação automatizada no servidor T480](../PREPARAR-DEPLOY-T480.md)
- [API HTTP](api.md)
- [Dados e fluxos da aplicação](data-and-flows.md)
- [Limitações e prioridades técnicas](limitations.md)

## Tecnologias

| Parte | Tecnologias encontradas |
| --- | --- |
| Interface | React 18, React Router, Axios, Bootstrap, React Icons, React Toastify |
| API | Python, FastAPI, Pydantic, Uvicorn |
| Persistência e autenticação | Firebase Admin SDK, Firestore, Firebase Authentication |
| Integração externa | Steam Web API e Steam Store API |
| Recomendações | Pandas, NumPy, scikit-learn (Random Forest), joblib |
| Hospedagem/configuração | Firebase Hosting (configuração presente), Docker Compose |

O README da raiz também lista XGBoost, mas o código atual usa `RandomForestClassifier` do scikit-learn.

## Estrutura do repositório

```text
GameTrackWeb/
├── backend/
│   ├── app/
│   │   ├── routers/       # Endpoints FastAPI
│   │   ├── services/      # Firebase Auth, Steam e recomendações
│   │   ├── models/        # Acesso ao Firestore e modelos de domínio
│   │   ├── schemas/       # Esquemas Pydantic
│   │   └── utils/         # Utilitários Steam
│   ├── requirements.txt
│   └── Dockerfile
├── Frontend/
│   ├── src/pages/         # Telas da aplicação
│   ├── src/components/    # Componentes compartilhados
│   └── src/services/api.js # Cliente Axios e token Bearer
├── assets/                # Capturas de tela do README
├── docs/                  # Esta documentação
└── docker-compose.yml
```

## Como acessar a API

Com a API em execução, o FastAPI oferece a documentação OpenAPI interativa em `http://localhost:8000/docs` e o esquema JSON em `http://localhost:8000/openapi.json`. A interface React usa `/api` como prefixo e, por padrão, aponta para `http://localhost:8000/api`.

Consulte [Instalação e configuração](setup.md) antes de iniciar os serviços. A configuração atual do Compose exige `backend/.env`; as credenciais do Firebase Admin precisam estar disponíveis no caminho configurado.

## Estado da documentação

Os endpoints e comportamentos descritos refletem os arquivos atuais. A documentação não implica que uma rota esteja segura só porque o cliente React a acessa após login: há endpoints no backend sem validação de token. Veja [Limitações](limitations.md) antes de expor a API publicamente.
