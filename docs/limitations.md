# Limitações conhecidas e prioridades

Esta lista é um retrato do código atual, não uma afirmação de que essas questões foram corrigidas.

## Segurança e privacidade

1. **Proteção da conta administrativa:** `GET /api/users/` exige a custom claim Firebase `admin: true`. Conceda essa claim apenas a contas operacionais confiáveis por código servidor e mantenha a chave Admin SDK protegida.
2. **Token em localStorage:** o frontend guarda ID token e refresh token em armazenamento acessível a JavaScript. Considerar o modelo de sessão e proteção contra XSS antes de produção.

## Integridade e comportamento

- A busca do jogo em `GameDetails` usa `gameData.appid` no update. Isso combina com os documentos Steam; registros manuais antigos que tenham sido criados antes da correção podem usar IDs Firestore gerados.
- A atualização Steam do perfil usa `create_user` via serviço, que substitui documento e pode descartar campos não presentes no schema.

## Robustez e operação

- `BackgroundTasks` não oferece fila durável, retry, progresso ou exclusão mútua de sincronizações/treinos concorrentes.
- Uma sincronização chama serviços externos por jogo de forma sequencial; pode sofrer limites da Steam e demorar em bibliotecas grandes.
- A API registra falhas, mas muitas rotinas retornam listas vazias ou valores padrão, dificultando diferenciar biblioteca realmente vazia de indisponibilidade externa.
- O diretório dos modelos é local e não aparece como volume persistente no Compose.
- O Compose inicia a API e o frontend, exige configuração Firebase local e monta os artefatos do modelo em volume; Firebase continua sendo um serviço remoto.
- A lista CORS é fixa em `main.py`; ambientes diferentes exigem ajuste.

## Qualidade e validação

- Os testes presentes agora verificam os retornos de autenticação básicos, mas ainda não cobrem persistência, integração Steam ou contratos completos frontend/backend. O workflow executa a suíte backend antes do deploy.
- O score informado após treinamento mede o conjunto de treino; não existe split/validação nem calibração das probabilidades.
- Várias exceções amplas (inclusive `except:`) escondem falhas e podem produzir progresso ou recomendações aparentemente válidas com dados incompletos.
- `backend/package.json` é um arquivo padrão sem scripts Python úteis; as dependências do backend estão em `requirements.txt`.

## Sequência sugerida para evolução

1. Revisar o tratamento de falha parcial do cadastro e a atualização do perfil Steam para preservar campos de perfil.
2. Introduzir fila persistente para sincronização/treino se a aplicação precisar escalar; persistir artefatos em armazenamento compartilhado.
3. Validar recomendador com dados separados e documentar métricas adequadas antes de apresentar scores como probabilidades.
4. Ampliar testes para persistência, fluxo de cadastro, sincronização Steam, metas e recomendações.
