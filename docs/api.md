# API HTTP

## Convenções

- Prefixo global: `/api`.
- Formato predominante: JSON.
- Para endpoints privados, enviar `Authorization: Bearer <Firebase ID token>`.
- O token é um Firebase ID token retornado pelo endpoint de login, não o refresh token.
- A API também expõe `/` como health/message simples.

Cadastro e login são públicos por definição. Rotas de dados exigem token e UID correspondente. A listagem global de usuários exige a custom claim Firebase `admin: true`.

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

Resposta de sucesso: mensagem, `uid` Firebase, estado informativo `background_sync` e os tokens `id_token`, `refresh_token` e `expires_in` usados para iniciar a sessão automaticamente. A validação Steam ocorre antes da criação da conta. A sincronização é agendada após a gravação do perfil.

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
| `GET /api/users/` | Lista usuários | Bearer e custom claim `admin: true` |
| `GET /api/users/{user_id}` | Busca o próprio perfil | Bearer e UID correspondente |
| `PUT /api/users/me/steam-id?new_steam_id=...` | Valida e atualiza Steam ID do usuário do token | Bearer obrigatório |

O frontend usa `GET /users/{uid}` e a atualização `/users/me/steam-id`. O cadastro de contas é feito por `/auth/register`; o endpoint alternativo de registro foi removido.

Para conceder a claim administrativa, uma operação confiável no servidor pode usar `firebase_admin.auth.set_custom_user_claims(uid, {"admin": True})`. Não disponibilize uma rota pública para isso. O usuário precisa obter um ID token novo após a alteração da claim.

## Jogos

| Método e caminho | Descrição | Auth atual |
| --- | --- | --- |
| `GET /api/games/{user_id}` | Lista jogos | Bearer e UID correspondente |
| `GET /api/games/{user_id}/{game_id}` | Lê um jogo | Bearer e UID correspondente |
| `POST /api/games/{user_id}` | Cria jogo validado por `GameCreate` e enriquece os dados pelo Steam AppID quando disponível | Bearer e UID correspondente |
| `PUT /api/games/{user_id}/{game_id}` | Atualiza campos enviados | Bearer e UID correspondente |
| `DELETE /api/games/{user_id}/{game_id}` | Remove jogo | Bearer e UID correspondente |

Jogos Steam e jogos criados manualmente usam o Steam `appid` como ID de documento. O POST exige `appid`; `name` pode ser omitido quando o AppID existe na Steam Store. Antes de gravar, consulta `appdetails` para preencher os metadados, sem exigir que o jogo pertença à biblioteca Steam do usuário. Se a consulta não encontrar o AppID e nenhum nome for enviado, responde HTTP 422. A listagem devolve os dados salvos no Firestore.

## Steam

### `POST /api/steam/sync/{user_id}/{steam_id}`

Agenda a sincronização e retorna `status: processing`. Exige Bearer, UID correspondente e Steam ID igual ao registrado no perfil. Não aguarda conclusão e não fornece um identificador consultável de tarefa.

## Metas

| Método e caminho | Descrição | Auth atual |
| --- | --- | --- |
| `GET /api/metas/{user_id}` | Lista metas e IDs dos documentos | Bearer e UID correspondente |
| `POST /api/metas/{user_id}` | Cria meta usando o JSON recebido e adiciona `id` | Bearer e UID correspondente |
| `PUT /api/metas/{user_id}/{meta_id}` | Atualiza meta | Bearer e UID correspondente |
| `DELETE /api/metas/{user_id}/{meta_id}` | Remove meta | Bearer e UID correspondente |

O corpo de criação é validado por `MetaCreate` e usa o contrato canônico:

```json
{
  "game_name": "Hades",
  "tipo": "TEMPO",
  "valor_meta": "50 horas",
  "data_limite": "2027-06-30"
}
```

`tipo` aceita `TEMPO` e `CONCLUSAO`. Meta `TEMPO` exige alvo numérico positivo; meta `CONCLUSAO` acompanha todas as conquistas Steam do jogo. Payloads antigos (`game`, `type`, `target`, `deadline`) continuam sendo normalizados para manter compatibilidade. A listagem responde com `game_name`, `tipo`, `valor_meta`, `data_limite`, `progresso_atual`, `percentual`, `status` e `id`.

## Recomendações

| Método e caminho | Descrição | Auth atual |
| --- | --- | --- |
| `GET /api/recommendations/{user_id}` | Gera/retorna até 10 recomendações e avisos | Bearer e UID correspondente |
| `GET /api/recommendations/export-csv/{user_id}` | Exporta atributos da biblioteca como CSV | Bearer e UID correspondente |
| `POST /api/recommendations/train/{user_id}` | Agenda treinamento | Bearer e UID correspondente |

A resposta de recomendação contém `recommendations` e `warnings`. Cada recomendação inclui `appid`, `name`, `probabilidade_finalizar` (percentual calculado pelo modelo e regras de status) e `genero`. O CSV pode conter dados derivados da biblioteca do usuário.

## Respostas de erro usuais

| HTTP | Significado nesta aplicação |
| --- | --- |
| 400 | Dados inválidos ou credenciais recusadas em alguns fluxos |
| 401 | Token inválido/ausente em rotas protegidas |
| 403 | Token válido, mas UID diferente do `user_id`, ou ausência da claim administrativa exigida |
| 404 | Recurso não encontrado ou dados insuficientes |
| 500 | Erro interno/Firebase ou falha não tratada |
| 502 | Falha de comunicação com Steam ou Firebase |

