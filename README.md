# H3 Incover Portal — PHP版

福岡市早良区の正式マスター170件を掲載する独立したローカル開発版です。既存Next.jsアプリへの依存はありません。GitHubの `codex/php-sawara-staging` ブランチで独立管理します。ConoHa配備は本人ログインとSSHホスト鍵確認待ちで、まだ行っていません。

## 確認・再起動

確認URL: http://127.0.0.1:8088/

このフォルダでPowerShellから `./start-local.ps1` を実行します。停止はCtrl+C。8088が使用中なら `./start-local.ps1 -Port 8089`。同梱済みの `.runtime/php/` を優先して利用し、なければPATH上のPHPを使います。PHP 8.2以降、PDO SQLiteが必要です。開発用コピーは公式配布のPHP 8.4.28で検証しました。このブランチに実行環境は同梱しません。PHP ZIPは公式リリース情報のSHA-256と一致確認済みです。

通常のPHP環境では `php scripts/import.php`、続いて `php -S 127.0.0.1:8088 -t public router.php` でも起動できます。SQLiteの初期取込は初回の起動スクリプトが行います。開発サーバーはlocalhost限定です。

## 実装

- トップ、地域・正式サービス種別・キーワードの複合検索、12件ずつの一覧、詳細、404。
- キーワードは事業所名・住所・サービス種別・運営法人を対象とし、スペース区切りはAND検索。
- 検索条件のURL保存とページ送りでの維持。既存のcity/ward検索にも対応。
- 施設URL `/facilities/{slug}`、施設ID、事業所番号を維持。末尾スラッシュも表示可能。
- 共通ヘッダー・フッター、スマートフォン対応、フォームのラベル、キーボード操作。
- 既存のhero.jpg、favicon、緑系配色・カードレイアウトを継承。外部フォント・JavaScriptへの依存なし。
- PDOプレースホルダー、HTMLエスケープ、安全な外部URL、公開状態の絞り込み。

## データ

元の `data/facilities.csv` 3,040件から「福岡県／福岡市／早良区」で170件を抽出。すべて公開状態 `true`。訪問介護69件、居宅介護支援60件、通所介護41件。件数はサービス単位です。対象170件のfacilityId・slug・officeNumberに重複はありません。

新フォルダ内の `data/facilities.csv` は地域別コピーです。既存プロジェクトの正式マスターではありません。全24列・列順・各値・UTF-8（BOMなし）を維持。抽出条件と元ファイルSHA-256は `data/provenance.json` に記録。今回は公的情報源との再照合は実施せず、既存マスターの更新日をそのまま表示しています。

将来の地域追加は `python scripts/extract.py SOURCE.csv NEW.csv --prefecture 福岡県 --city 福岡市 --ward 早良区` の要領で新しい地域別ファイルを作り、内容確認後に `php scripts/import.php NEW.csv` で取り込みます。新しいIDはここでは採番せず、承認された正式マスターのIDを使います。

取込は全入力検証後、トランザクション内でIDにより追加・更新します。同じCSVを再取込しても増殖しません。既存slug変更を拒否し、CSVから消えた行を自動削除しません。明示的な非公開化は承認済みデータの `isPublished=false` を取り込みます。物理削除の自動処理はありません。地域・種別の選択肢はDBから自動集計されます。

## MySQL・ConoHaへの移行

PHPのPDO MySQL実装を用意しています。新規の専用DBで `config.example.php` を `config.local.php` に複製して接続情報を設定し、`php scripts/import.php` でテーブル作成・投入します。環境変数 `PORTAL_DSN`、`PORTAL_DB_USER`、`PORTAL_DB_PASSWORD` でも指定できます。MySQL用テーブルはInnoDB／utf8mb4で、番号は文字列です。認証情報はGit管理対象外。

公開ドキュメントルートには `public/` のみを対応させ、`src/`、`data/`、`storage/`、設定ファイルは公開領域外に置きます。`public/index.php` はひとつ上のディレクトリの `src/bootstrap.php` を参照します。ConoHa側のディレクトリ配置に合わせる必要があるため、実配備前に配置を確認してください。`.htaccess` はApacheのURL書き換え用です。

未検証：実MySQLへの接続・取込、ConoHaのApache設定と配備。SSHホスト鍵の真正性確認も未解決です。配備時は提供元の信頼できる経路で指紋を照合し、確認済み鍵を固定して接続します。鍵チェック無効化は行いません。ユーザーによるFileZilla転送を前提にせず、接続確立・公開承認後にCodexが配備を実行する想定です。

## 検証

- PHP構文チェック。
- `python -X utf8 tests/verify.py`: 元マスターとの完全一致、ハッシュ不変、検索、全15ページ、全170詳細、非公開ファイルの404、入力検証。
- `php tests/import-check.php`: 隔離DBで再取込、欠落行の保持、非公開化、異常データ拒否、URL変更時のロールバック。
- ブラウザでPC画面・390px幅の検索フォームと詳細画面、地域＋訪問介護＋「昭代」で3件表示から詳細への遷移を確認。横方向のはみ出しなし。
- 元マスターとの比較は環境変数 `PORTAL_MASTER_CSV` に正式CSVの絶対パスを指定して実行します。自動検証結果は `tests/output/verification.json`。テスト用DB・CSVは `storage/` に保持。

MySQLの実機検証結果をSQLiteの検証で代替したものとして扱わないでください。

## 今回作成したファイル

`public/index.php`、`public/.htaccess`、`public/assets/site.css`、`public/assets/hero.jpg`（コピー）、`public/assets/favicon-h3.png`（コピー）、`src/bootstrap.php`、`scripts/import.php`、`scripts/extract.py`、`config.example.php`、`start-local.ps1`、`.gitignore`、`data/facilities.csv`（抽出コピー）、`data/provenance.json`、`storage/.gitkeep`、`tests/verify.py`、`tests/import-check.php`、`README.md`。

ローカル生成物：`.runtime/`（公式PHP ZIP・展開物・ローカル設定）、`storage/`（DB・取込テスト用データ）、`tests/output/`（検証結果）。既存プロジェクトのファイルは変更していません。本番データ・Git履歴・リモート環境の変更、施設データの外部送信はいずれもありません。

## 配備前の状態

施設IDはDBと既存URLに保持し、利用者向け画面には表示しません。対象は早良区170件のみ。既存main・公式サイト・INFO・DNSは変更しません。非公開検証環境には専用MySQL DBと認証を用意し、未認証でアクセスできないことを確認してからデータを投入します。SSHは別経路で確認済みのホスト鍵を固定してStrictHostKeyChecking=yesで接続します。公開領域はpublicのみ。配備先が未確定のため、実機用の接続設定・公開切替スクリプトはまだ登録していません。
