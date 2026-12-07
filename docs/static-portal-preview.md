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

本番公開・全国対応は未実施。公式サイト、INFO、本番DNS、正式マスターは今回の記録・保存作業で変更しない。
