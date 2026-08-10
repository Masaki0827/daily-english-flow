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

- TypeScript UIのフレームワーク（Next.js、React + Vite等）
- ユーザー認証の要否
- 日記履歴を長期保存するか
- checkpointerの本番ストレージ
- APIレスポンスをsnake_caseのまま使うか、camelCaseへ変換するか（現状はsnake_caseで実装済み。フロント実装時に決める）
- `GET /diary-sessions/{sessionId}`（状態再取得）をMVPに含めるか。1日1回運用なら省略も検討可
