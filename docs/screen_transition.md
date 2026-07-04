
# 画面遷移・処理フロー図

メイン画面を中心に、テキスト・ファイルの暗号化/復号、および鍵生成の処理フローです。

```mermaid
%%{init: {'flowchart': {'curve': 'linear'}}}%%
flowchart TD
    A[メイン画面: GUI]

    A --> B[「鍵生成」ボタン押下]
    B --> C[CipherServiceでFernet鍵生成]
    C --> D[FileRepositoryで.keyファイル保存]
    D --> E[画面に「鍵生成成功」を表示]
    E --> A

    A --> F[「鍵読み込み」ボタン押下]
    F --> G[ファイルダイアログから.keyを選択]
    G --> H[アプリケーションに鍵をセット]
    H --> A

    A --> I[テキスト暗号化・復号ボタン押下]
    I --> J[入力テキスト & セットされた鍵をチェック]
    J --> K[CipherServiceでFernet処理実行]
    K --> L[結果をEncryptionResultとして返却]
    L --> M[結果テキストエリアを更新]
    M --> A

    A --> N[ファイル暗号化・復号ボタン押下]
    N --> O[FileRepositoryで対象ファイルをバイナリ読み込み]
    O --> K
    L --> P[FileRepositoryで別名ファイルとして保存]
    P --> Q[完了ダイアログを表示]
    Q --> A

    A --> R[エラー発生: 鍵不一致・ファイル未選択等]
    R --> S[エラーメッセージダイアログ表示]
    S --> A

```
