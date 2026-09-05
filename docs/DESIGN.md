# Daily English Flow 設計書

## 1. 目的

ユーザーが英語日記を入力し、文法修正、表現の候補選択、語彙学習を一つの流れで行えるWebアプリを作る。

この設計書は、現在のPythonコードを活かしながら、TypeScript製UIとLangGraphを接続するための現時点の方針を定める。

## 2. スコープ

### MVPに含めるもの

- 英語日記の入力
- Geminiによる文法修正
- 文法修正後の全文に対する3種類のpolish候補の生成
- ユーザーによるpolish候補の選択
- 選択した文章からの語彙リスト生成
- 各ステップのローディングとエラー表示

### MVPに含めないもの

- SNS機能
- 日記の公開・共有
- 複数のAIモデル選択
- 複雑なユーザー権限
- 学習スコアやゲーミフィケーション

## 3. システム構成

```mermaid
flowchart LR
    UI[TypeScript UI] -->|HTTPS / JSON| API[Python API]
    API --> GRAPH[Compiled LangGraph]
    GRAPH --> AGENTS[Gemini Agents]
    AGENTS --> GEMINI[Gemini API]
    GRAPH --> CHECKPOINT[(Checkpointer)]
```

### 責務

| レイヤー | 責務 |
| --- | --- |
| TypeScript UI | 入力、選択、進捗、結果、エラーの表示 |
| Python API | HTTPの入出力検証、セッション識別、LangGraphの呼び出し |
| LangGraph | Nodeの実行順序、状態、中断・再開の管理 |
| Node | `DiaryState`とAgentの入出力の変換 |
| Agent | Geminiへの問い合わせと応答の検証 |
| Checkpointer | `thread_id`ごとの中間状態の保存 |

TypeScriptからLangGraphを直接呼び出さない。UIはPython APIのみを知り、LangGraphの`Command`やcheckpoint形式はAPI内部に隠蔽する。

## 4. UIフロー

UIは次の3ステップに絞る。

```mermaid
flowchart TD
    A[1. 日記を入力] --> B[文法修正と全文polishを実行]
    B --> D[2. 3つのpolish候補を表示]
    D --> E[1つ選択]
    E --> F[3. 完成文と語彙リストを表示]
```

### 画面1: Diary input

- 複数行の英語入力
- `Check grammar`ボタン
- 入力が空の場合は無効
- 実行中は二重送信を防止

### 画面2: Review and polish

- 原文と文法修正後の文章を並べて表示
- 3つのpolish候補をカード表示
- 1つ選択して次へ進む

### 画面3: Learning result

- 選択したpolish文
- 語彙リスト
- 最初からやり直すボタン

## 5. LangGraphワークフロー

```mermaid
flowchart LR
    START --> GRAMMAR[grammar_node]
    GRAMMAR --> POLISH[polish_node]
    POLISH --> SELECT_POLISH[select_polish_node]
    SELECT_POLISH -->|interrupt| UI[候補を1つ選択]
    UI -->|resume| SELECT_POLISH
    SELECT_POLISH --> VOCAB[vocab_node]
    VOCAB --> END
```

`workflow.compile()`後のグラフをAPI層が保持する。ボタン操作ごとにcompileしない。

```python
def build_diary_workflow(checkpointer):
    workflow = StateGraph(DiaryState)
    # add_node / add_edge
    return workflow.compile(checkpointer=checkpointer)
```

- 開発・テスト: `InMemorySaver`
- ブラウザ更新やサーバー再起動後も復元する環境: SQLiteまたはPostgreSQL等の永続checkpointer

### 利用モデルについて

`gemini-2.5-flash`は2026年8月時点で新規ユーザーへの提供が停止されている（`404 NOT_FOUND`）ため、`app/agents/diary_agent.py`内の全呼び出しを`gemini-3.1-flash-lite`に切り替え済み。無料枠対象・低コストのlite系モデルであれば代替可能。Gemini側のモデル提供終了は事前告知なしに発生することがあるため、404発生時はまずモデル名の廃止状況を確認する。

## 6. State設計

MVP時点の推奨形は次の通り。

```python
from typing import TypedDict


class DiaryState(TypedDict, total=False):
    original_text: str
    grammar_checked_result: str
    polished_result: list[str]
    selected_polish: str
    vocab_list_result: list[VocabularyItem]
```

`total=False`にするのは、ワークフロー開始時点では後続フィールドがまだ存在しないため。Node内では必要な値の存在を検証する。

`polish_node`は`grammar_checked_result`の全文を対象にする。`vocab_node`はユーザーが最終的に選んだ`selected_polish`を入力にする。

## 7. API設計

Python APIにはFastAPIを使用する想定とする。APIはUI向けの語彙で入出力し、LangGraphの内部表現をそのまま返さない。

### セッション開始

`POST /api/v1/diary-sessions`

```json
{
  "originalText": "I go to the movie yesterday."
}
```

```json
{
  "sessionId": "generated-thread-id",
  "status": "awaiting_polish_selection",
  "originalText": "I go to the movie yesterday.",
  "grammarCheckedResult": "I went to the movie yesterday.",
  "polishedResult": [
    "I went to see a movie yesterday.",
    "Yesterday, I visited the cinema.",
    "I enjoyed a film at the cinema yesterday."
  ]
}
```

### polish候補の選択

`POST /api/v1/diary-sessions/{sessionId}/polish-selection`

```json
{
  "selectedPolish": "Yesterday, I visited the cinema."
}
```

```json
{
  "sessionId": "generated-thread-id",
  "status": "completed",
  "selectedPolish": "Yesterday, I visited the cinema.",
  "vocabListResult": [
    {"word": "visited", "meaningJa": "訪れた"},
    {"word": "cinema", "meaningJa": "映画館"}
  ]
}
```

### 状態再取得（⚠️未実装）

`GET /api/v1/diary-sessions/{sessionId}`

ブラウザ更新後の復帰に使用する。未完了の場合は、現在の`status`とその時点までの結果を返す。

現時点では未実装。`select_polish`エンドポイント内で`graph.aget_state()`を使ったセッション存在チェック（404/409）は実装済みなので、同じ仕組みでGETエンドポイントを追加できる見込み。

### ステータス

```text
awaiting_polish_selection
completed
failed
```

API内では`sessionId`をLangGraphの`thread_id`として使用する。UIが`thread_id`というLangGraph用語を意識する必要はない。

**⚠️ 実装との差分**: 現在の実装（`app/api/schemas.py`）はこの節のcamelCase例とは異なり、`session_id` / `grammar_checked_result` / `polished_result` / `selected_polish` / `vocab_list_result`のsnake_caseのままJSONを返している。`status`フィールドも未実装（`polish-selection`のセッション状態確認は404/409のHTTPステータスで表現している）。フロントエンド実装時にcamelCase変換を導入するか、snake_caseのままTypeScript型を定義するかは未決定（[15. 未決定事項](#15-未決定事項)に追記）。

## 8. TypeScript側の型

```typescript
type DiarySessionStatus =
  | "awaiting_polish_selection"
  | "completed"
  | "failed";

type DiarySession = {
  sessionId: string;
  status: DiarySessionStatus;
  originalText: string;
  grammarCheckedResult?: string;
  polishedResult?: string[];
  selectedPolish?: string;
  vocabListResult?: VocabularyItem[];
  error?: string;
};

type VocabularyItem = {
  word: string;
  meaningJa: string;
};
```

Python内部は`snake_case`、HTTP JSONはTypeScriptに合わせて`camelCase`とする。FastAPIのPydantic schemaでaliasを定義し、変換をAPI層に集約する。型の二重管理を減らす場合は、将来OpenAPI schemaからTypeScript型を生成する。

## 9. エラー設計

APIエラーは次の共通形式にする。

```json
{
  "error": {
    "code": "GEMINI_GENERATION_FAILED",
    "message": "Could not generate polished text."
  }
}
```

- `400`: 入力値が不正
- `404`: セッションが存在しない
- `409`: 現在のstatusでは実行できない操作
- `422`: API schemaの検証失敗
- `500`: 予期しないサーバーエラー
- `502`/`503`: Geminiまたは外部サービスの失敗

UIにはスタックトレースやAPIキーを返さない。

**⚠️ 実装との差分**: 上記のstatus codeの使い分け自体は実装済み（`app/api/routes/diary.py`）。ただし、レスポンスボディはこの節の`{"error": {"code": ..., "message": ...}}`形式ではなく、FastAPI標準の`{"detail": "..."}`形式をそのまま使っている。`code`（機械可読なエラー種別）は無く、`message`相当の文字列のみ。フロントで種類別のハンドリングが必要になった時点で、この節の形式への統一を検討する。

## 10. ディレクトリ構成案

```text
daily-english-flow/
├── app/
│   ├── agents/
│   ├── api/
│   │   ├── routes/
│   │   └── schemas.py
│   ├── graph/
│   ├── nodes/
│   ├── prompts/
│   ├── schemas/
│   └── main.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── features/diary/
│   │   ├── lib/api/
│   │   └── types/
│   └── package.json
├── tests/
│   ├── test_agents.py
│   ├── test_nodes.py
│   ├── test_graph.py
│   └── test_api.py
├── docs/
│   └── DESIGN.md
└── pyproject.toml
```

TypeScript UIを同一リポジトリの`frontend/`に置くmonorepo構成を推奨する。別リポジトリでもAPI境界は変わらない。

## 11. セキュリティ

- Gemini APIキーはPythonサーバーの環境変数にのみ保存する
- TypeScriptバンドルにAPIキーを含めない
- CORSは開発UIと本番UIのoriginに限定する
- テキスト長に上限を設ける
- ログに日記本文やAPIキーを不要に出力しない
- 本番ではセッションIDだけで他人の日記を取得できないよう所有者を検証する

## 12. テスト方針

| 対象 | テスト内容 |
| --- | --- |
| Agent | Gemini clientをmockし、prompt、JSON parse、返値を確認 |
| Node | Agentをmockし、Stateからの入力と部分更新を確認 |
| Graph | 偽Agentとcheckpointerで実行順序、interrupt、resumeを確認 |
| API | HTTP status、JSON schema、session/status遷移を確認 |
| UI | 3ステップの表示とAPI失敗時の操作を確認 |

## 13. 実装状況（2026-08-06時点）

節11で挙げていた項目は、以下の通りおおむね解消済み。

1. ✅ `build_diary_workflow(checkpointer)`として実装済み
2. ✅ 戻り値の型注釈を`CompiledStateGraph`に修正済み
3. ✅ `polish_node`は`grammar_checked_result`の全文を受け取る
4. ✅ `select_polish_node`（interrupt Node）を`polish -> vocab`間に追加済み
5. ✅ `grammar_checked_result`に統一済み
6. ✅ 各Nodeが入力を検証し、不正時は`ValueError`を送出（API層で400に変換）
7. ✅ `vocab_node.py`の入力は`selected_polish`に統一済み
8. ✅ FastAPI（`app/api/`）、Pydantic schema、CORS設定を追加済み（origin直書きのまま。後述）
9. ⬜ TypeScript UI（`frontend/`）：`package.json`と空ディレクトリ構成のみ。実装は未着手
10. ✅ Node（`tests/test_nodes.py`は空スタブ）、Agent、Graph、APIのテストを追加済み（`tests/test_agents.py`, `tests/test_graph.py`, `tests/test_api.py`）

### 当初の設計になかった追加対応

- `check_grammar` / `polish_text` / `make_vocab_list`のGemini呼び出しとレスポンスparseを`try/except`で囲み、`GeminiServiceError`として集約。API層では`502`に変換（節9の想定通り）
- `select_polish`エンドポイントで`graph.aget_state()`によるセッション存在・状態チェックを追加し、404（未存在）/409（選択待ちでない＝二重送信等）を返す
- `original_text`に`Field(min_length=1)`を付与し、空文字をAPI schema段階（422）で弾く
- `lifespan`起動時に`GEMINI_API_KEY`未設定を検知して起動を失敗させる
- `response_model`（`DiarySessionCreateResponse` / `PolishSelectionResponse`）をエンドポイントに付与し、Swagger UIに型を反映
- `app/schemas/state.py`の`VocabularyItem`を`typing.TypedDict`から`typing_extensions.TypedDict`に変更（Python 3.11でPydantic v2のresponse_modelとして使うために必要）
- `gemini-2.5-flash`が新規ユーザー提供終了になったため`gemini-3.1-flash-lite`へ切り替え（節5参照）
- `VOCAB_PROMPT`に「英検2級以上のレベルの語彙を優先する」制約を追加

### 未対応・保留中の項目

- `GET /diary-sessions/{sessionId}`（状態再取得）は未実装（節7参照）
- レスポンスJSONのcamelCase化、エラーレスポンスの`{"error": {"code": ...}}`形式は未対応（節7・9参照）
- checkpointerは`MemorySaver`のままで、サーバー再起動でセッションが失われる
- CORS originが`http://localhost:5173`に直書き（環境変数化は未対応）
- `session_id`は`datetime.now().strftime("%Y-%m-%d")`のままで、同日複数回の作成で衝突しうる（1日1回運用のMVPでは許容と判断）

## 14. 実装順序

1. ✅ `DiaryState`のフィールド名と必須性を整理
2. ✅ 3つのNodeとNode testを完成
3. ✅ polish候補選択用のinterrupt Nodeを1つ追加
4. ✅ checkpointerを受け取るworkflow builderを完成
5. ✅ Graph testで中断・再開を確認
6. 🔶 FastAPIの3つの操作を実装（セッション開始・polish選択は完了、状態再取得は未実装）
7. ✅ API testを追加
8. ⬜ TypeScript UIの3画面を実装（次のフェーズ）
9. ⬜ ローディング、リトライ、エラー表示を追加
10. ⬜ 永続checkpointerとデプロイ構成を決定

## 15. 未決定事項

### 決定済み（2026-09-04）

- ~~TypeScript UIのフレームワーク~~ → **React + Vite**で実装済み
- ~~ユーザー認証の要否~~ → **導入する。Googleログインのみ**（[16. 認証と継続記録](#16-認証と継続記録)）
- ~~checkpointerの本番ストレージ~~ → **Neon（PostgreSQL）**。`AsyncPostgresSaver` + コネクションプール

### 未決定のまま

- 日記履歴を一覧・再閲覧する画面を作るか（`diary_sessions`テーブルの導入で技術的には可能になる）
- APIレスポンスをsnake_caseのまま使うか、camelCaseへ変換するか（現状はsnake_caseで実装済み。§16の認証APIもsnake_caseで揃える）
- `GET /diary-sessions/{sessionId}`（状態再取得）をMVPに含めるか
- OpenAPI schemaからTypeScript型を生成するか（`app/api/schemas.py`と`frontend/src/types/schemas.ts`の手動同期を解消する手段。§16でエンドポイントが増えるため優先度は上がる）

## 16. 認証と継続記録

2026-09-04策定。§15で保留していた「ユーザー認証の要否」に対する結論と、それに伴う継続記録（streak）機能の設計を定める。

### 16.1 背景と要件の変化

MVPは「自分ひとりが1日1回使う」前提だった。そのため`session_id`を`datetime.now().strftime("%Y-%m-%d")`とし、§13で「1日1回運用のMVPでは許容」と判断していた。

要件が次のように変わったため、この妥協は成立しなくなる。

- **友人も利用する**（複数ユーザー）
- 実務に近い構成で開発する

複数ユーザーになると、日付をセッションIDにする現行方式では**全員が同じセッションを共有し、互いの日記を上書き・閲覧できてしまう**。§11の「本番ではセッションIDだけで他人の日記を取得できないよう所有者を検証する」が、努力目標から必須要件になる。

**認証の導入と`session_id`の変更は、切り離せない1セットの変更として扱う。**

### 16.2 決定事項（サマリ）

| 項目 | 決定 | 理由 |
| --- | --- | --- |
| 認証手段 | **Googleログインのみ** | パスワード保存・確認メール・リセット導線が丸ごと不要になり、実装量とセキュリティ責任が大幅に減る |
| トークンの運搬 | **HttpOnly Cookie** | JavaScriptから読めないため、XSSでセッションを奪取されない |
| セッションの表現 | **不透明トークン + `sessions`テーブル** | 失効させられる。JWTより実装が少なく、秘密鍵の管理も不要 |
| ドメイン構成 | **`app.` / `api.` のサブドメイン分割** | 同一サイト扱いとなり`SameSite=Lax`が使える |
| 「1日」の定義 | **`Asia/Tokyo`固定** | サーバーのUTCをそのまま使うと日本時間の朝9時に日付が変わる |
| 1日1回の強制 | **DBのunique制約** | アプリ側の`if`では同時リクエストをすり抜ける |
| streakの基準 | **日記の作成日**（ログイン日ではない） | 「毎日書く」を促すのが目的。開くだけで伸びるのは無意味 |
| streakのリセット | **遅延評価**（読むときに計算） | バッチ処理・cronが一切不要になる |

**メール/パスワード認証は採用しない。** 実装量の大半が「パスワードを忘れた」導線（メール送信基盤、リセットトークンの発行・失効・有効期限）に費やされ、本体の数十行に対して不釣り合いに大きい。Googleアカウントを持たない利用者が現れた時点で再検討する。

### 16.3 インフラ構成

```text
app.example.com   → Cloudflare（フロント：静的アセット）
api.example.com   → バックエンドのホスティング（FastAPI）
                    → Neon（PostgreSQL）
```

`app.example.com`と`api.example.com`は登録可能ドメインが同じ`example.com`のため、ブラウザからは**same-site**と判定される。よって`SameSite=Lax`のCookieが正常に送信され、Safari等のサードパーティCookie遮断の対象にもならない。

オリジンは異なるためCORSは引き続き必要。`app/api/app.py`の`CORS_ALLOWED_ORIGINS`に本番フロントのoriginを設定する。`allow_credentials=True`は設定済み（Cookie送信に必須）。ワイルドカードとの併用は仕様上禁止されているため、originは明示列挙する。

**DNS設定の注意**: `api.example.com`のレコードはCloudflareのプロキシをOFF（グレーの雲）にする。ONにするとタイムアウトやヘッダの扱いが変わり、原因の切り分けが難しくなる。

#### 代替構成（ドメインを使わない場合）

ドメインを取得しない場合は、**Cloudflare Workerで単一オリジンにまとめる**。

```text
xxx.workers.dev/        → 静的アセット
xxx.workers.dev/api/*   → バックエンドへプロキシ
```

same-originになるためCookieの問題は構造的に消え、CORS設定も不要になる。ただしコンポーネントが1つ増え、障害時の切り分けが増える。

なお`pages.dev`・`workers.dev`はPublic Suffix Listに登録されており、`a.pages.dev`と`b.pages.dev`は**別サイト**として扱われる。無料ホスティングのサブドメイン同士を揃えてCookieを共有することはできない。

**§16.4以降の設計（認証フロー・データモデル・認可・streak）は、どちらの構成でも同一。**後から切り替えても書き直しは発生しない。

### 16.4 認証フロー

サーバー主導のリダイレクトフローを採用する。**アクセストークンがJavaScriptに一度も触れない**構成である。

```mermaid
sequenceDiagram
    participant U as ブラウザ
    participant F as app.example.com
    participant A as api.example.com
    participant G as Google

    U->>F: ログインボタン（ただのリンク）
    U->>A: GET /api/v1/auth/google/login
    A->>A: state と PKCE を生成
    A-->>U: 302 → Google
    U->>G: 認証・同意
    G-->>U: 302 → /auth/google/callback?code&state
    U->>A: GET /api/v1/auth/google/callback
    A->>G: code を交換（client_secret 使用）
    G-->>A: id_token / sub / email
    A->>A: users を upsert、sessions に1行作成
    A-->>U: Set-Cookie + 302 → app.example.com
    U->>A: GET /api/v1/auth/me（Cookie 自動送信）
    A-->>U: ユーザー情報 + streak
```

`state`はCSRF対策、PKCEは認可コード横取り対策として必須とする。

**GIS（Google Identity Services）によるブラウザ内完結方式は採用しない。** ID tokenがJavaScriptに渡るため、HttpOnly Cookieの利点が失われる。

### 16.5 セッションの表現

**JWTは使わない。** 不透明なランダム文字列をCookieに入れ、実体は`sessions`テーブルで管理する。

| | JWT | 不透明トークン + DB（採用） |
| --- | --- | --- |
| 失効 | できない（期限切れを待つのみ） | 行を削除するだけ |
| 秘密鍵 | `JWT_SECRET`が必要 | 不要 |
| 検証 | 署名検証 | DBを1回引く |
| 実装量 | ライブラリが必要 | 標準ライブラリのみ |

友人が利用する以上「特定の端末をログアウトさせる」「全セッションを切る」は現実的な要求になる。JWTではこれができない。DB参照が1回増えるが、計測では`graph.aget_state`が0.00秒であり、このアプリの規模では誤差である。

**生のトークンはDBに保存しない。** SHA-256のハッシュを主キーとする。DBが漏洩しても、それだけではセッションを乗っ取れない。パスワードをハッシュ化するのと同じ考え方。

- 生成: `secrets.token_urlsafe(32)`
- Cookie属性: `HttpOnly; Secure; SameSite=Lax; Path=/`
- **`Domain`属性は指定しない**（省略すると`api.example.com`限定になる。`.example.com`にすると全サブドメインへ送られ攻撃面が広がる）
- 有効期限: 30日

### 16.6 データモデル

現在このアプリは自前のテーブルを1つも持たず、Neonにあるのは`checkpointer.setup()`が作ったLangGraphの4テーブル（`checkpoints` / `checkpoint_blobs` / `checkpoint_writes` / `checkpoint_migrations`）のみである。認証の導入にあたり、以下3テーブルを新設する。

```sql
users
  id               uuid primary key
  email            text unique not null
  google_sub       text unique not null      -- Googleの不変な一意ID
  current_streak   int  not null default 0
  longest_streak   int  not null default 0
  last_entry_date  date                      -- 最後に日記を書いた日（JST）
  created_at       timestamptz not null default now()

sessions
  token_hash   text primary key              -- 生のトークンではなくSHA-256
  user_id      uuid not null references users(id) on delete cascade
  expires_at   timestamptz not null
  created_at   timestamptz not null default now()

diary_sessions
  id           uuid primary key              -- LangGraphの thread_id
  user_id      uuid not null references users(id) on delete cascade
  entry_date   date not null                 -- JSTでの日付
  status       text not null                 -- §7 のstatus
  created_at   timestamptz not null default now()

  constraint one_entry_per_day unique (user_id, entry_date)
```

#### 設計上の要点

**所有者情報をcheckpointの中に入れない。** `DiaryState`に`user_id`を足す方法は採らない。checkpointテーブルはLangGraphのものでスキーマは向こうの都合で変わり、「このユーザーの日記一覧」のようなクエリも現実的に書けない。**所有関係は自前テーブルで持つ。**

**`google_sub`で紐付ける（emailではない）。** メールアドレスは変更されうるため、同一性の判定には使わない。

**`password_hash`列は作らない。** Googleのみに確定したため、使わない列は用意しない。必要になった時点でマイグレーションを1つ足す。

**`diary_sessions.id`はuuid4、`entry_date`は別カラム。** 日付を主キーにすると複数ユーザーで衝突する。「1日1回」は`unique (user_id, entry_date)`という**制約**で表現し、識別子はUUIDのままとする。これにより§13で保留していた`session_id`の問題が解消する。

**「1日」は`Asia/Tokyo`で固定する。** サーバーがUTCで動くと日本時間の朝9時に日付が変わってしまう。

```python
from zoneinfo import ZoneInfo
JST = ZoneInfo("Asia/Tokyo")

def today_jst() -> date:
    return datetime.now(JST).date()
```

将来の海外利用に備えるなら`users.timezone`を持たせるが、現時点では固定とする。**変更すると全ユーザーのstreakがずれるため、後から変えにくい決定として扱う。**

#### マイグレーション管理

自前テーブルを持つ以上、**Alembicを導入する。** `checkpointer.setup()`はLangGraphのテーブルしか面倒を見ない。本番と開発でスキーマがずれる事故を防ぐため、認証の実装より前に整える。

#### 環境の分離

Neonの**ブランチ機能**を使い、`production`から`development`ブランチを作る。ローカルの`.env`は`development`を指す。友人の本番データを開発中に破壊しないための措置。無料枠のまま利用できる。

### 16.7 連続記録（streak）

#### 基準

**日記の作成日を基準とする。** ログイン日ではない。アプリを開いただけで連続日数が伸びるのは、学習を促すという目的に反する。

#### 更新（日記作成時）

`diary_sessions`のINSERTと**同一トランザクション内**で行う。別々にすると片方だけ成功した状態が生まれ、値がずれる。

```text
today = today_jst()
last  = user.last_entry_date

if last == today:
    既に今日書いている（unique制約で弾かれるはず）
elif last == today - 1日:
    current_streak += 1          # 連続継続
else:
    current_streak = 1           # 初回、または途切れていた

longest_streak  = max(longest_streak, current_streak)
last_entry_date = today
```

`last is None`（初回）は`else`に落ちて`1`になる。

#### 表示（遅延評価）

**保存値をそのまま返さない。** 読み出し時に計算する。

```text
today = today_jst()

if last_entry_date is None:      表示 = 0
elif last_entry_date >= today - 1日:  表示 = current_streak   # 継続中
else:                            表示 = 0                     # 途切れている
```

**「昨日まで書いていれば継続中」とする。** 今日まだ書いていないユーザーのstreakを0と表示すると、朝起きた瞬間に記録が消えたように見える。

DBの`current_streak`は書き換えない。次に日記を書いたとき更新ロジックが`else`に落ちて自動的に`1`になるため、**明示的なリセット処理もcronも不要**である。

`users`の3カラムは高速に読むためのキャッシュであり、真実の情報源は`diary_sessions`の行（日付の集合）である。ずれた場合は再計算できる。

### 16.8 認可

**認証（ログインしているか）と認可（そのデータの持ち主か）は別物。** `session_id`をUUIDにしても「推測されにくい」だけで、漏れたUUIDを持つ者は誰でもアクセスできる。

FastAPIの依存性注入で表現する。

```python
async def get_current_user(request: Request) -> User:
    # Cookieのトークンをハッシュ化して sessions を引く
    # 無い / 期限切れなら 401

async def get_owned_session(session_id: UUID, user: User = Depends(get_current_user)):
    # diary_sessions を引き、user_id が一致しなければ 404
```

**一致しないときは403ではなく404を返す。** 403は「そのIDは存在するが権限がない」と教えてしまい、IDの存在確認に悪用される。

`app/api/routes/diary.py`の全エンドポイントをこの依存経由にする。**1箇所でも漏れると他人の日記を読み書きできる。**

### 16.9 API設計

#### 新規エンドポイント

```text
GET  /api/v1/auth/google/login       → Googleへリダイレクト
GET  /api/v1/auth/google/callback    → Cookie発行 → フロントへリダイレクト
POST /api/v1/auth/logout             → sessions の行を削除 + Cookie破棄
GET  /api/v1/auth/me                 → ユーザー情報 + streak
```

`GET /auth/me`のレスポンス:

```json
{
  "email": "user@example.com",
  "current_streak": 5,
  "longest_streak": 12,
  "has_written_today": false
}
```

**`has_written_today`をサーバーが返す。** フロントで日付判定をさせない。ブラウザのタイムゾーンは端末設定次第で、サーバーのJST判定と食い違うため。

#### 既存エンドポイントの変更

| エンドポイント | 変更内容 |
| --- | --- |
| `POST /diary-sessions/` | `Depends(get_current_user)`を追加。`session_id`を`uuid4()`に変更。同日2回目は**409**（unique制約違反を捕捉）。レスポンスに`entry_date`と更新後のstreakを含める |
| `POST /diary-sessions/{id}/polish-selection` | `Depends(get_owned_session)`を追加 |
| `GET /diary-sessions/{id}` | §7の未実装分。認可の仕組みができた後に追加すると自然 |

#### ファイル構成

既存の流儀（`app/api/routes/`配下にリソースごと）に揃える。

```text
app/api/routes/
├── __init__.py
├── diary.py
└── auth.py        ← 新設。tags=["auth"]
```

`tags`は`/docs`での見出し分けとクライアント自動生成の分割単位に使われる。実行時の動作には影響しない。

#### CSRF

`SameSite=Lax`はクロスサイトのPOSTにCookieを送らないため、実質的にCSRFを防げる。状態変更を伴う操作が増えた段階でCSRFトークンの併用を再検討する。

### 16.10 フロントエンド設計

#### ルーターの導入

現在`App.tsx`は`<DiaryFlow />`を直接描画しておりルーターがない。OAuthのコールバック後の遷移先を扱うため`react-router`を追加する。

#### ディレクトリ

既存の`features/diary/`と同じ流儀。

```text
frontend/src/features/auth/
├── AuthContext.tsx      認証状態を全体で共有
├── useAuth.ts           useDiaryFlow と同じ思想のフック
├── LoginScreen.tsx
└── LoginScreen.css
```

#### 認証状態の型

`DiaryFlowState`と同じく**判別可能なユニオン**で表現する。

```typescript
type AuthState =
  | { status: "loading" }                    // 起動直後、/auth/me 確認中
  | { status: "authenticated"; user: User }
  | { status: "unauthenticated" }
```

**`"loading"`を必ず入れる。** これが無いと起動直後に一瞬ログイン画面がちらつく。

#### `lib/api` の変更

- `request`に`credentials: "include"`を追加（これが無いとCookieが送られない）
- **401の共通処理を`request`に集約する。** `ApiError`は既に`status`を持つため、認証状態のリセットを1箇所に書ける
- 認証用は`lib/api/auth.ts`として新設し、`request`のみ共通化する

#### `DiaryFlowState`への影響

「今日はもう書いた」状態を表す4つ目のステップを追加する。

```typescript
| { step: "already_written_today"; entry_date: string }
```

`stepNumberFor`の引数は`DiaryFlowState["step"]`に変更済みのため、この追加により`switch`の網羅性チェックが正しい位置でエラーを出す。

#### ローカル開発時の注意

`frontend/.env`が`http://127.0.0.1:8000`になっている。**`127.0.0.1`と`localhost`はブラウザにとって別サイト**であり、このままではCookieが送られない。**`http://localhost:8000`に変更する。**フロントが`localhost:5173`、APIが`localhost:8000`なら、ポートが違ってもsame-site（SameSite判定にポートは含まれない）。

### 16.11 Google Cloud Console の設定

- OAuth 2.0 クライアントIDとシークレットを発行
- **承認済みリダイレクトURI**に開発用・本番用の両方を登録する（記述ミスが最頻出のつまずき）
- スコープは`openid` / `email` / `profile`のみ（非機密スコープ）

#### 公開ステータス

| ステータス | ログインできる範囲 |
| --- | --- |
| テスト（初期値） | 登録した最大100人のみ |
| 本番 | Googleアカウントを持つ誰でも |

**まずテストモードのまま友人のメールアドレスを登録して運用する。** 非機密スコープのみのためGoogleの審査は不要で、後から本番へ切り替えられる。切り替え時にはホームページやプライバシーポリシーのURL、および承認済みドメインの登録を求められる場合があるため、実際の必要項目はコンソールの表示に従って確認する。

### 16.12 セキュリティ（§11への追記）

- セッショントークンは生のままDBに保存せず、SHA-256ハッシュを保存する
- Cookieは`HttpOnly; Secure; SameSite=Lax`、`Domain`属性は指定しない
- `client_secret`と`DATABASE_URL`はサーバーの環境変数にのみ置き、フロントのバンドルに含めない
- **所有者不一致は404で応答する**（403は存在を教えてしまう）
- 日記本文は個人データである。ログに出力しない（§11の既存方針を維持）

#### レート制限について

`unique (user_id, entry_date)`の制約が、そのままGemini APIのコスト防御として機能する。

```text
1ユーザー = 1日1セッション = Gemini 3回（grammar / polish / vocab）
利用者10人 = 1日30回
```

無料枠に対して十分小さい。1日1回の仕様が意図せず利用量の上限にもなっている。

### 16.13 既存データの移行

Neonのcheckpointテーブルには`thread_id`が日付（例: `2026-08-10`）の行が41件ある。これらは**所有者を特定できない**（誰が書いたかの記録がない）。

**削除する。** 開発中の試験データであり、無理に移行すると`users`に架空の行を作ることになる。認証導入時にクリーンな状態から始める。

```sql
-- 実行前に必ず内容を確認する
TRUNCATE checkpoints, checkpoint_blobs, checkpoint_writes;
```

### 16.14 実装順序

1. ⬜ ドメイン取得 → `app.` / `api.` を割り当て、DNS設定
2. ⬜ Google Cloud Console：OAuthクライアント作成、リダイレクトURI登録、テストユーザーに友人を追加
3. ⬜ Neonに`development`ブランチを作成、ローカル`.env`を向ける
4. ⬜ **Alembic導入** → `users` / `sessions` / `diary_sessions`を作成
5. ⬜ `/auth/google/login` → `/callback` → Cookie発行（**ブラウザのみで検証。フロント未着手**）
6. ⬜ `get_current_user` → `GET /auth/me` → `POST /auth/logout`
7. ⬜ 日記APIに認可を追加、`session_id`をuuid4化、既存41行を削除
8. ⬜ **認可のテストを追加**（他人のセッションは404 / 未認証は401）
9. ⬜ **GitHub Actions**で`pytest`と`tsc -b`を自動実行
10. ⬜ フロント：ルーター導入 → `AuthContext` → ログイン画面
11. ⬜ `frontend/.env`を`localhost`に修正、`credentials: "include"`と401処理を追加
12. ⬜ streakの表示、`already_written_today`ステップの追加

**5〜8ではフロントを一切触らない。** OAuthフローはブラウザで直接URLを叩けば検証でき、認証付きエンドポイントは`/docs`から確認できる。認証とUIを同時に作ると、どちらが原因で失敗しているのか切り分けられなくなる。

### 16.15 この節で残る未決定事項

- ログアウト以外のセッション管理（「全端末からログアウト」のUIを作るか）
- `sessions`の期限切れ行をどう掃除するか（当面は放置でも動作するが、定期削除を入れるか）
- 一般公開（公開ステータスを本番へ）に踏み切るか。踏み切る場合、プライバシーポリシーの掲示が必要になる
- 日記履歴の一覧画面（§15参照。`diary_sessions`の導入で技術的には可能になる）
