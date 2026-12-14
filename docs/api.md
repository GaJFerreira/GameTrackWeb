# API HTTP

## Convenções

- Prefixo global: `/api`.
- Formato predominante: JSON.
- Para endpoints que validam autenticação, enviar `Authorization: Bearer <Firebase ID token>`.
- O token é um Firebase ID token retornado pelo endpoint de login, não o refresh token.
- A API também expõe `/` (health/message simples) e `/api/test-firebase` (escreve um documento de teste no Firestore).

> **Atenção:** as rotas listadas abaixo não têm todas o mesmo nível de autenticação. A tabela marca o comportamento atual do código; endpoints sem validação não devem ser expostos como dados privados.

## Autenticação

### `POST /api/auth/register`

Cria uma conta Firebase, grava perfil no Firestore e agenda sincronização Steam.

```json
{
  "email": "jogador@example.com",
  "password": "senha",
  "steam_id": "76561198000000000"
}
```

Resposta de sucesso: mensagem, `uid` Firebase e estado informativo `background_sync`. A validação Steam ocorre antes da criação da conta. A sincronização é agendada após a gravação do perfil.

### `POST /api/auth/login`

```json
{ "email": "jogador@example.com", "password": "senha" }
```

Retorna `id_token`, `refresh_token` e `expires_in`. Erros de credenciais retornam HTTP 400 com a mensagem do Firebase.

### `GET /api/auth/me` — Bearer obrigatório

Valida o ID token e retorna claims decodificadas em `user` (inclui normalmente `uid`). Token inválido/expirado resulta em 401.

## Usuários

| Método e caminho | Descrição | Auth atual |
| --- | --- | --- |
| `POST /api/users/register` | Registro alternativo através do serviço de usuário | Não |
| `GET /api/users/` | Lista usuários | Não |
| `GET /api/users/{user_id}` | Busca perfil | Não |
| `PUT /api/users/me/steam-id?new_steam_id=...` | Valida e atualiza Steam ID do usuário do token | Bearer obrigatório |

O frontend usa principalmente `GET /users/{uid}` e a atualização `/users/me/steam-id`. O endpoint alternativo de registro chama `create_user_and_sync_steam`, que não está definido no `user_service.py` atual; portanto, não é um fluxo confiável na implementação presente.

## Jogos

| Método e caminho | Descrição | Auth atual |
| --- | --- | --- |
| `GET /api/games/{user_id}` | Lista jogos | Bearer e UID correspondente |
| `GET /api/games/{user_id}/{game_id}` | Lê um jogo | Bearer e UID correspondente |
| `POST /api/games/{user_id}` | Cria jogo | Verificação incompleta; ver observação |
| `PUT /api/games/{user_id}/{game_id}` | Atualiza campos enviados | Bearer e UID correspondente |
| `DELETE /api/games/{user_id}/{game_id}` | Remove jogo | Bearer e UID correspondente |

Jogos Steam sincronizados usam o Steam `appid` como ID de documento. O POST manual cria documento com ID Firestore automático. O corpo das operações de escrita é um objeto JSON. A listagem atualmente devolve os dados Firestore sem acrescentar ID do documento.

Observação: `POST /games/{user_id}` declara `token` como parâmetro opcional comum, não como dependência Bearer. Sem jogo, aceita uma chamada sem token e devolve mensagem de payload vazio; com payload, a ausência de token resulta em 401. Não é uma forma consistente de autenticação.

## Steam

### `POST /api/steam/sync/{user_id}/{steam_id}`

Agenda a sincronização e retorna `status: processing`. Não aguarda conclusão e não fornece um identificador consultável de tarefa. O endpoint não valida token no código atual.

## Metas

| Método e caminho | Descrição | Auth atual |
| --- | --- | --- |
| `GET /api/metas/{user_id}` | Lista metas | Não |
| `POST /api/metas/{user_id}` | Cria meta usando o JSON recebido e adiciona `id` | Não |
| `PUT /api/metas/{user_id}/{meta_id}` | Atualiza meta | Não |
| `DELETE /api/metas/{user_id}/{meta_id}` | Remove meta | Não |

O router aceita campos JSON sem validação por schema Pydantic. O frontend envia atualmente `game`, `type`, `target` e `deadline`. Já `MetaModel.update_goals` espera campos como `game_name`, `tipo`, `valor_meta`, e valores de tipo `TEMPO` ou `CONCLUSAO`; portanto os nomes e valores não estão alinhados e o progresso automático pode não encontrar as metas criadas pela interface.

## Recomendações

| Método e caminho | Descrição | Auth atual |
| --- | --- | --- |
| `GET /api/recommendations/{user_id}` | Gera/retorna até 10 recomendações e avisos | Não |
| `GET /api/recommendations/export-csv/{user_id}` | Exporta atributos da biblioteca como CSV | Não |
| `POST /api/recommendations/train/{user_id}` | Agenda treinamento | Não |

A resposta de recomendação contém `recommendations` e `warnings`. Cada recomendação inclui `appid`, `name`, `probabilidade_finalizar` (percentual calculado pelo modelo e regras de status) e `genero`. O CSV pode conter dados derivados da biblioteca do usuário.

## Respostas de erro usuais

| HTTP | Significado nesta aplicação |
| --- | --- |
| 400 | Dados inválidos ou credenciais recusadas em alguns fluxos |
| 401 | Token inválido/ausente em rotas protegidas |
| 403 | Token válido, mas UID diferente do `user_id` solicitado |
| 404 | Recurso/dados insuficientes, embora alguns handlers convertam indevidamente o erro em 500 |
| 500 | Erro interno/Firebase ou falha não tratada |
| 502 | Falha de comunicação com Steam na validação |

