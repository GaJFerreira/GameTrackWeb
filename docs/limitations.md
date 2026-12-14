# Limitações conhecidas e prioridades

Esta lista é um retrato do código atual, não uma afirmação de que essas questões foram corrigidas.

## Segurança e privacidade

1. **Autorização inconsistente:** metas, recomendações, exportação CSV, treinamento, sincronização Steam, listagem/busca de usuários e registro alternativo não exigem token. Ter rotas protegidas no React não protege chamadas diretas à API. Aplicar validação Firebase e conferir UID em todas as operações pertencentes a usuário.
2. **Senha no fluxo de perfil:** a senha é adicionada a `UserCreate` e passada a `register_user_db`, embora o perfil final não precise dela. Remover esse campo do objeto persistido e manter credenciais exclusivamente no Firebase Authentication.
3. **Chaves Steam em URL HTTP:** `steam_services.py` constrói chamadas para `http://api.steampowered.com` com a chave como query string. Usar HTTPS e evitar expor chaves em logs/tráfego sem TLS.
4. **Endpoint de teste Firebase público:** `/api/test-firebase` escreve continuamente em um documento fixo e não exige autenticação. Remover ou proteger em ambiente de produção.
5. **Token em localStorage:** o frontend guarda ID token e refresh token em armazenamento acessível a JavaScript. Considerar o modelo de sessão e proteção contra XSS antes de produção.

## Integridade e comportamento

- `GET /games/{user_id}/{game_id}` captura seu próprio HTTPException de 404 e o converte em 500.
- Exportação CSV captura exceções HTTP intencionais e as converte em 500.
- `POST /games/{user_id}` tem parâmetro de token opcional sem `Depends(verify_token)` e uma exceção de payload vazio voltada a testes.
- A busca do jogo em `GameDetails` usa `gameData.appid` no update, enquanto o ID pode vir do documento; os documentos Steam usam appid, mas adições manuais usam IDs Firestore gerados.
- A tela de metas e o atualizador de metas usam nomes e enumerações de campos diferentes (`game/type/target/deadline` contra `game_name/tipo/valor_meta/data_limite`).
- Usuários e metas podem ser retornados sem ID em algumas rotas, embora o frontend espere IDs em certas operações.
- A atualização Steam do perfil usa `create_user` via serviço, que substitui documento e pode descartar campos não presentes no schema.
- O fluxo de registro cria conta Auth antes de gravar o perfil; falha na segunda etapa pode deixar conta órfã.

## Robustez e operação

- `BackgroundTasks` não oferece fila durável, retry, progresso ou exclusão mútua de sincronizações/treinos concorrentes.
- Uma sincronização chama serviços externos por jogo de forma sequencial; pode sofrer limites da Steam e demorar em bibliotecas grandes.
- A API registra falhas, mas muitas rotinas retornam listas vazias ou valores padrão, dificultando diferenciar biblioteca realmente vazia de indisponibilidade externa.
- O diretório dos modelos é local e não aparece como volume persistente no Compose.
- O Compose inicia a API e o frontend, exige configuração Firebase local e monta os artefatos do modelo em volume; Firebase continua sendo um serviço remoto.
- A lista CORS é fixa em `main.py`; ambientes diferentes exigem ajuste.

## Qualidade e validação

- Os testes presentes são superficiais e não testam autorização, persistência, consistência Firestore, integração Steam ou contrato frontend/backend.
- O score informado após treinamento mede o conjunto de treino; não existe split/validação nem calibração das probabilidades.
- Várias exceções amplas (inclusive `except:`) escondem falhas e podem produzir progresso ou recomendações aparentemente válidas com dados incompletos.
- `backend/package.json` é um arquivo padrão sem scripts Python úteis; as dependências do backend estão em `requirements.txt`.
- README menciona XGBoost, mas o algoritmo implementado é Random Forest.

## Sequência sugerida para evolução

1. Padronizar autenticação e autorização por UID em todas as rotas e retirar rotas de teste em produção.
2. Eliminar senha do perfil Firestore e criar um fluxo de registro que trate falha entre Firebase Auth e Firestore.
3. Definir schemas de request/response para jogos e metas; alinhar payloads entre React, API e `MetaModel`.
4. Corrigir status HTTP, IDs retornados e conversões de minutos/horas da interface.
5. Migrar integração Steam para HTTPS e tratar timeout, rate limits e respostas parciais de modo observável.
6. Introduzir fila persistente para sincronização/treino se a aplicação precisar escalar; persistir artefatos em armazenamento compartilhado.
7. Validar recomendador com dados separados e documentar métricas adequadas antes de apresentar scores como probabilidades.
8. Expandir testes para contratos, permissões, fluxos de registro, sincronização, metas e recomendações.
