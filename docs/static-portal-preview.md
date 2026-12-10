# 静的版Portal：検証環境への配備記録

## 2026-12-07 配備結果

検証URL: https://preview.h3incover.com/

ユーザーがConoHa WINGのファイルマネージャーで手動配備し、次の結果を報告済み。

- HTTPSでのトップページ表示
- 福岡市早良区170施設の掲載
- 施設検索
- シークレットウィンドウでの認証要求
- 認証後の正常なサイト表示

上記はユーザーによる確認結果。今回の記録作業でCodexが配備後のサイトを再検証したものではない。施設詳細ページとスマートフォン表示はローカル版では確認済みだが、配備後の個別確認結果は未報告。

## 保存した成果物

`scratch/h3-portal-static/` に以下を保存する。

- `build.py`: Python標準ライブラリだけで静的HTMLとZIPを生成
- `search.js`: ブラウザ内での検索・絞り込み・ページ送り
- `assets/`: 生成元のCSS・画像
- `data/facilities.csv`: 早良区170施設の抽出データ（正式マスターはリポジトリ直下の `data/facilities.csv`）
- `portal-site.zip`: 今回配備した内容の一括配備用ZIP

生成元を単独で保存できるよう画像・CSSを同フォルダ内へコピーし、旧PHP版への参照を解消。ZIPから既に除外済みだった独自認証用 `.htaccess` は、今後の生成でも作成しない。画面・機能・データは変更しない。

## 再生成・ローカル確認

リポジトリ直下で実行する（Python 3）。

```powershell
python scratch/h3-portal-static/build.py
python -m http.server 8091 --bind 127.0.0.1 --directory scratch/h3-portal-static/dist
```

ローカルURL: http://127.0.0.1:8091/

生成処理は当該フォルダの `dist/` を再作成し、`portal-site.zip` を更新する。`dist/` は生成物としてGit管理対象外。入力CSVが存在する場合はそのデータを使用するため、正式マスターの変更は自動反映されない。既存施設ID・slugを維持する。

## ConoHa標準機能による一括配備

対象サーバー: `wing-2022-10-29-15-26`

1. サイト管理の対象を `preview.h3incover.com` にする。
2. 「サイトセキュリティ → ディレクトリアクセス制限」でルート `/` の認証を設定する。配備前に保護を有効にする。
3. ファイルマネージャーで `/public_html/preview.h3incover.com/` を開く。
4. `portal-site.zip` をアップロードし、このディレクトリ直下へ展開する。
5. `index.html`、`assets/`、`facilities/` がドメイン直下にあることを確認する。
6. 未認証・認証後の両方でHTTPSと表示・検索・詳細ページを確認する。

Windows上のZIP保存場所:

```text
C:\Projects\care-portal_v2 - Codex\scratch\h3-portal-static\portal-site.zip
```

ZIP内に外側のサイトフォルダはない。ConoHaが管理する `.htaccess` はZIPに含めず、上書きしない。認証情報はGit・ドキュメント・ZIPへ記録しない。既存ファイルは勝手に削除せず、同名ファイルの上書きが必要な更新では対象とバックアップを確認してから進める。

確認URL:

- https://preview.h3incover.com/
- https://preview.h3incover.com/facilities/
- https://preview.h3incover.com/facilities/facility-0322/

## 運用範囲

PHP・MySQL・独自認証・SSHは不要。自動配備は構築していない。今後も再生成したZIPを標準ファイルマネージャーで一括配備できる。HTMLのnoindexとrobots.txtのDisallowは検証用であり、非公開保護そのものはConoHa標準アクセス制限が担う。

2026-12-07時点では本番公開・全国対応は未実施。公式サイト、INFO、本番DNS、正式マスターは記録・保存作業で変更しない。

## 2026-12-09 本番公開

本番URL: https://portal.h3incover.com/

ユーザーが本番公開成功を報告。SSLの有効化とシークレットウィンドウでの正常なトップページ表示はユーザー確認済み。掲載範囲は早良区170施設のまま。3,040件への拡張は公開後の別作業とする。

### 本番公開用成果物と手順

1. 既存の静的版から次のコマンドで本番ZIPを生成する。

   ```powershell
   python scratch/h3-portal-static/build.py --production
   ```

2. 出力は `scratch/h3-portal-static/dist-production/` と `scratch/h3-portal-static/portal-site-production.zip`。検証用の `dist/`・`portal-site.zip` は保持する。
3. 公開用は通常HTMLの `noindex,nofollow` を除去し、404.htmlは維持する。robots.txtは `User-agent: *` と `Allow: /`。その他の内容は検証用ZIPと一致することを作成時に確認済み。
4. 手動配備先は `/public_html/portal.h3incover.com/`。ファイルマネージャーでZIPをアップロードし、index.htmlとassets・facilities等がドメイン直下になるよう展開する。既存ファイルの削除や無関係なファイルの上書きは行わない。
5. portalのDNS・SSLを手動で設定し、認証なしでHTTPS表示できることを確認する。検証用のアクセス制限を本番へコピーしない。公式サイト・INFOの設定は対象外。

上記は案内した配備手順。実際のDNSレコード値や管理画面の操作履歴は取得していない。今回CodexによるConoHa操作、DNS変更、再配備は行っていない。

本番ZIP SHA-256: `ae2013a5d3b1e3c0d5e1939afa030c0e33f1582ce1062342521c93d72e1849a7`

### Codexによる本番確認結果（2026-12-09）

- HTTPSのトップ・施設一覧が認証なしでHTTP 200。
- ブラウザで一覧170件、初期表示1–12件、2ページ目13–24件を確認。
- 地域「福岡市早良区」＋種別「訪問介護」で69件。さらに「ももの木」で1件。
- 検索結果から施設詳細へ遷移し、名称・所在地・電話番号・地図リンクを確認。ブラウザで記録されたエラーなし。
- robots.txtはHTTP 200、`Allow: /`。
- トップ・一覧および170施設詳細でnoindexなし、X-Robots-Tagなし。
- 掲載170施設すべてで既存形式 `/facilities/<slug>` から末尾スラッシュ付きの同じslugへ到達し、HTTP 200と対応する施設名を確認（170/170成功）。掲載対象外の旧URLは今回の確認範囲外。
- `/404.html` の `noindex,nofollow` 維持を確認。このファイルへの直接アクセスはHTTP 200。存在しないURLのエラー処理は今回の確認範囲外。

今回保存する変更は本番用生成オプション、生成フォルダのGit除外、公開用ZIP、この公開記録のみ。認証情報は記録しない。画面・機能・施設データ・ID・slugを変更せず、mainへのマージは行わない。

## 2026-12-10 中央区追加・267件の本番公開

ユーザーが中央区97件の追加と、早良区170件を合わせた267件の本番公開完了を報告。本番URLは https://portal.h3incover.com/ 。公開完了はユーザー報告に基づく記録であり、Codexによる本番再確認は行っていない。

- 検証環境ではトップページ、地域追加、中央区の施設詳細の正常表示をユーザーが確認済み。
- 中央区97件の内訳：訪問介護48件、居宅介護支援35件、通所介護14件。
- 正式マスターから全項目を維持して抽出し、既存の早良区170件、施設ID、slug、詳細URLを維持。
- 既存の `build.py` で検証用・本番公開用ZIPを生成。各273 HTMLページ、267施設詳細、ZIP整合性を確認済み。
- 両ZIPは本番用のrobots設定を除き内容が一致。本番用は通常HTMLのnoindexを除去し、404.htmlでは維持、robots.txtは `Allow: /`。
- 画面・機能・生成スクリプト・正式マスターの変更なし。Codexによる配備・DNS変更・外部送信なし。

267件版の保存対象：`scratch/h3-portal-static/data/facilities.csv`、`portal-site.zip`、`portal-site-production.zip`。後続のエリア追加で同名成果物を更新するため、267件版はこの公開記録とともに作業ブランチのコミットへ保存する。

267件版ZIPのSHA-256：

- 検証用：`926271f3e14aed43cfc092236c9f2d836a1c1a6bcb63a32eec066e4d609a6078`
- 本番用：`ae028cf5a9a9a977fda2f665c81d60d5749c40e805b4ffb6cd00bcb6c5233419`
