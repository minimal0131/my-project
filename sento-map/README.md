# 銭湯MAP

タトゥーOKとされる銭湯・日帰り温泉109施設のカタログ(静的サイト)。
料金・サウナの有無・定休日は2026-12-16調査・2026-12-22更新時点、車時間は朝霞駅からの目安。

## 見る

```bash
python3 -m http.server 8000 -d site    # http://localhost:8000
```

## 写真なしの一般公開版

```bash
python3 tools/build_public.py          # public/ に生成(Pillow不要)
```

写真とその取得元、朝霞駅からの車時間を含まない。施設・地域ごとのページとサイトマップも作る。
公開は `.github/workflows/publish-public.yml` を手動で実行したときだけ行われる
(事前に GitHub の Settings > Pages で Source を「GitHub Actions」にする)。

## 構成

```
data/facilities.json   正本データ(CSVは同内容の確認用)
data/photo-sources.json  差し替え・追加した写真の取得元(施設id→写真の順のURL。nullは最初のZIPからの写真で取得元不明)
tools/build.py         データとサムネイルの生成(要 Pillow)
tools/build_public.py  写真なしの一般公開版の生成
site/                  写真つきの手元用。このまま一般公開しない
  index.html  css/style.css  js/app.js
  js/data.js           生成物。直接編集しない
  js/prefectures.js    都道府県界(地図タイルが届かないときの下地)
  vendor/leaflet/      地図ライブラリ 1.9.4
  assets/              元写真417枚(リポジトリには含めない)
  thumbs/              一覧用サムネイル(生成物。同上)
```

## データや写真を直したら

`data/facilities.json` か `site/assets/` を更新し、`python3 tools/build.py` を実行する。
公式情報で料金・定休日を確認できていない施設は `recheck: true` とし、カードに「要確認」と出す。
一覧の先頭に出す写真は `tools/build.py` の `LEAD` で指定する。

## 写真について

写真は画像検索や各施設・組合・紹介サイトから集めたもので、再公開の可否を確認していない。
公開リポジトリに載せないよう `.gitignore` で除外しているため、クローンした場合は
書き出しZIPの `site/assets/` を置いてから `tools/build.py` を実行する。

## 出典

- 地図: [地理院タイル](https://maps.gsi.go.jp/development/ichiran.html)(淡色地図)
- 都道府県界: 地球地図日本(国土地理院)を加工([jpn-atlas](https://github.com/biskwikman/jpn-atlas) 経由、BSD-3-Clause)
- 題字: Yuji Syuku(SIL Open Font License 1.1)をアウトライン化
