# Dados e fluxos

## Estrutura Firestore

O código organiza os documentos por UID Firebase:

```text
users/{uid}
├── games/{game_document_id}
└── metas/{meta_document_id}
```

### Perfil (`users/{uid}`)

Campos usados pelo esquema e serviços: `email`, `steam_id`, `personaname`, `realname`, `avatar`, `profileurl` e `loccountrycode`. O cadastro constrói também `UserCreate`, que possui `password`; `register_user_db` converte os dados para um dicionário antes de criar `User`. Como `User` não declara senha, Pydantic normalmente a descarta ao validar o perfil final, mas a senha é passada desnecessariamente pelo modelo/serviço e deve ser eliminada da camada de persistência de forma explícita.

### Jogo (`users/{uid}/games/{appid}`)

O `GameBase` define, entre outros:

| Grupo | Campos principais |
| --- | --- |
| Identificação Steam | `appid`, `name`, `img_icon_url`, `img_logo_url` |
| Uso | `playtime_forever` (minutos segundo Steam), `horas_jogadas` (calculado na sincronização) |
| Organização pessoal | `status`, `interesse`, `nota_pessoal`, `data_compra`, `tipo_cadastro` |
| Dados de jogo | `genero`, `desenvolvedor`, `publisher`, descrições, idiomas e data de lançamento |
| Loja | `preco`, `metacritic`, requisitos, categorias |
| Conquistas | `conquistas_totais`, `conquistas_obtidas` |

Status aceitos pelo enum: `Não Iniciado`, `Não Tenho Interesse`, `Quero Jogar`, `Iniciado`, `Jogando`, `Finalizado`, `Pausado`, `Abandonado`. Interesse: `N/A`, `Alto`, `Médio`, `Baixo`. A sincronização protege campos de organização pessoal ao atualizar um jogo que já existe.

### Meta (`users/{uid}/metas/{meta_id}`)

O schema Python define `tipo` como `TEMPO` ou `CONCLUSAO`, `valor_meta`, `progresso_atual`, `data_limite` e status `EM_ANDAMENTO`, `CONCLUIDA` ou `EXPIRADA`. O model também grava/calcula `game_name` e `percentual`. Contudo, o frontend atual usa as chaves `game`, `type`, `target`, `deadline`. Essa incompatibilidade afeta a atualização automática. A listagem do router retorna `to_dict()` e não garante adicionar o ID do documento; a criação adiciona `id` ao conteúdo.

## Cadastro e login

1. O browser envia email, senha e Steam ID a `/auth/register`.
2. A API consulta a Steam para validar o perfil.
3. Firebase Authentication cria a conta.
4. A API busca dados básicos do perfil Steam e grava o perfil em Firestore.
5. Uma tarefa em segundo plano inicia sincronização Steam.
6. O frontend chama `/auth/login`, recebe tokens e os mantém em `localStorage`.
7. O cliente Axios envia o ID token como Bearer nas chamadas seguintes.

O login não implementa renovação automática com o refresh token; o interceptor remove ambos os tokens ao receber 401 e redireciona para `/login`.

## Sincronização da biblioteca

1. A API chama `IPlayerService/GetOwnedGames` com o Steam ID e a chave de API.
2. Para cada jogo, consulta detalhes da loja e estatísticas de conquistas.
3. Calcula `horas_jogadas` arredondando `playtime_forever / 60`.
4. Valida cada jogo com `GameBase` e grava em lotes de até 10.
5. Se o documento já existe, atualiza dados Steam sem substituir campos pessoais protegidos; caso contrário, cria o documento.
6. Atualiza metas e tenta treinar o classificador.

A rotina processa jogos sequencialmente e pode levar tempo. Falhas gerais são registradas no log e retornam lista vazia; não há um endpoint de progresso da tarefa. Uma chamada imediata da biblioteca após solicitar sincronização pode ocorrer antes da conclusão.

## Recomendações

O serviço converte estados em um alvo binário: `Finalizado` é classe positiva, demais status são negativos. Recursos incluem tempo jogado, nota pessoal, Metacritic, interesse, idade de lançamento, preço e vetores binários de gênero/categorias. Para treinar, filtra estados que representam jogos ainda não iniciados/pretendidos e exige pelo menos cinco registros e duas classes. O modelo é Random Forest por usuário, serializado com joblib.

Se não houver modelo utilizável, a aplicação tenta treinar; se não puder, usa score básico igual para todos e ajusta score por status. Os valores apresentados como “probabilidade de finalizar” não devem ser interpretados como probabilidades calibradas: não há validação holdout e o score de treinamento é calculado sobre os mesmos dados de ajuste.

## Metas e conquistas

`MetaModel.update_goals` é chamado ao final da sincronização Steam. Meta de tempo compara horas jogadas ao objetivo numérico extraído de `valor_meta`. Meta de conclusão consulta conquistas Steam e calcula obtidas/totais. Não há job agendado; o progresso só é recalculado quando a sincronização acontece. O formato esperado pelo model difere do payload atual da tela de metas.
