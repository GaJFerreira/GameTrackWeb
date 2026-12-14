# Arquitetura

## Componentes

```mermaid
flowchart LR
    Browser[React no navegador] -->|HTTP JSON /api| API[FastAPI]
    API --> Auth[Firebase Authentication]
    API --> Firestore[(Cloud Firestore)]
    API --> Steam[Steam Web API / Store API]
    API --> ML[scikit-learn e arquivos joblib]
    Browser --> Hosting[Firebase Hosting configurado]
```

O frontend é uma SPA React. `App.js` configura React Router, mantém o estado de login em memória e considera o usuário autenticado quando existe `token` no `localStorage`. `src/services/api.js` centraliza Axios, injeta `Authorization: Bearer <token>` e remove os tokens ao receber HTTP 401.

O backend monta routers sob o prefixo `/api`. O Firebase Admin é inicializado em `app/database.py`; Firestore é usado por serviços e modelos para dados da aplicação. A autenticação de login chama o endpoint REST Identity Toolkit do Firebase; a verificação de token usa `firebase_admin.auth.verify_id_token`.

## Módulos do backend

| Módulo | Responsabilidade |
| --- | --- |
| `routers/auth_router.py` | Cadastro, login e validação do token `/auth/me` |
| `routers/user_router.py` | Leitura e alteração do perfil Steam |
| `routers/game_router.py` | CRUD da biblioteca de jogos |
| `routers/steam_router.py` | Agenda sincronização da biblioteca Steam |
| `routers/meta_router.py` | CRUD de metas |
| `routers/recommendations_router.py` | Recomendações, exportação CSV e treinamento |
| `services/steam_services.py` | Validação do Steam ID, detalhes de loja, conquistas e sincronização |
| `services/ai_services.py` | Preparação de atributos, treinamento e classificação do backlog |
| `models/game_model.py` | Leitura e gravação em lote de jogos no Firestore |
| `models/meta_model.py` | Recalcula progresso de metas durante sincronização |

## Rotas da interface

| Caminho | Página | Exige login no cliente |
| --- | --- | --- |
| `/` | Home | Não |
| `/login` | Login | Não; redireciona para biblioteca se já autenticado |
| `/cadastro` | Cadastro | Não; redireciona para biblioteca se já autenticado |
| `/biblioteca` | Biblioteca Steam | Sim |
| `/jogo/:id` | Detalhes e edição do jogo | Sim |
| `/metas` | Metas | Sim |
| `/recomendacoes` | Recomendações | Sim |
| `/perfil` | Perfil e logout | Sim |

Essa é uma proteção de navegação no browser; ela não substitui a autorização na API.

## Serviços externos

- **Firebase Authentication:** cria contas e emite ID token e refresh token. O login é realizado via Firebase Identity Toolkit.
- **Cloud Firestore:** armazena documentos em coleções de usuários, jogos e metas.
- **Steam Web API:** valida o Steam ID, recupera jogos pertencentes ao usuário, perfil e conquistas.
- **Steam Store API:** recupera metadados públicos de jogos, incluindo descrições, gêneros, desenvolvedores e imagens.

## Processamento em segundo plano

FastAPI `BackgroundTasks` é usado no cadastro e na rota de sincronização. A requisição responde antes da conclusão, mas o trabalho continua no mesmo processo web: não há fila persistente ou acompanhamento de estado. Uma sincronização busca dados de loja e conquistas jogo a jogo, grava lotes de até 10 jogos, recalcula metas e tenta treinar o modelo.

## Persistência do modelo de recomendação

Os artefatos são salvos como `app/models_data/model_<user_id>.pkl`, relativo ao diretório de trabalho do processo. Em containers efêmeros ou múltiplas instâncias, os modelos podem não persistir ou não estar disponíveis em todas as instâncias. Arquivos joblib também não devem ser carregados de fontes não confiáveis.
