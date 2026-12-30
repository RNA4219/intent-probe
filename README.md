# Intent Probe

**仕様どおりに動いても、顧客がまだ困る場面はあるか。**

顧客の発言と仕様から、解釈によって次の判断が変わる場面を探すエージェントスキルです。聞き取りの前に一問を選び、回答を得た後は、どの判断を改め、どの実測を残すかを整理します。

[最初の一問](#最初の一問) ・ [使い方](#使い方) ・ [スキル本体](skills/intent-probe/SKILL.md) ・ [通し事例](skills/intent-probe/references/casebook.md) ・ [試用集](tests/scenarios.md)

## 最初の一問

```text
$intent-probe
経理担当の面談記録（4月8日）「月末に全員分を一度に落としたい。
毎回、誰の分が抜けたか照合するのが大変」
仕様 第2版「指定した月に発行済みの領収書を一つのZIPにまとめる」
この仕様で困り事が残る場面を探して。
```

> **分かっていること**　経理担当は照合に手間がかかると言っています。仕様でまとめられるのは発行済みの領収書です。
>
> **仮説**　誰の分がまだ発行されていないかを把握したいのかもしれません。ダウンロードの回数が減れば十分という解釈もあります。
>
> **差が出る場面**　仮に対象者が20人で、発行済みの19人分を一度に取得できても、残る1人を特定するには名簿との突き合わせが必要です。
>
> **仮説を退ける条件**　不足分は別の台帳ですでに分かっていて、個別に保存する手間だけが問題だと確認できた場合です。
>
> **経理担当への一問**　20人中19人分がまとめて届いた月に、そこからどんな作業を終えれば月末の処理を締められますか？

これは架空の入力に対する自己点検の例です。回答を得る前に「未発行者一覧が必要」と確定しません。

### 回答が後から変わったら

経理責任者から「未発行者は全拠点で台帳を見れば分かる」と回答が届きました。翌日、「台帳を使えるのは本社だけ。支店の照合手順は分からない」と訂正されました。

| 判断 | 訂正後にどう扱うか |
|---|---|
| 本社で19件を一度に取得できた実測 | そのときの結果を残す |
| 支店でも台帳で未発行者が分かるという前提 | 取り下げる。支店の代替手段は未確認 |
| 一覧を新設する案 | まだ決めない。支店の締め担当に「直近の締めで、誰の分がそろっていないかを何で確かめましたか？」と聞く |

回答の訂正を、新しい機能の承認や過去の不合格に読み替えません。[入力から訂正までの経過](skills/intent-probe/references/casebook.md)を追えます。

## 迷っていることから選ぶ

| こんなとき | 使う手順 |
|---|---|
| 同じ面談が要望一覧に3回出てくる | [発言、転載、実測、規程を区別する](skills/intent-probe/references/evidence.md) |
| 画面では完了したが、次の人が手で直している | [受け手の結果まで追い、古い答えでも通る照合を見つける](skills/intent-probe/references/outcomes.md) |
| やり直すとなぜか成功する | [最後に一致した地点と、回避策が変えた条件を探す](skills/intent-probe/references/diagnosis.md) |
| 平均は良くなったのに個々の担当者が困っている | [同じ内訳や待ち時間で比べ、欠測による上下限を求める](skills/intent-probe/references/measurement.md) |
| 要望を見落としたという指摘を採るべきか迷う | [旧手順でも通る確認や、反例を防ぐ既存の仕組みを調べる](skills/intent-probe/references/challenge.md) |
| 先月の結論を別拠点で使えるか知りたい | [実際に使われた条件を特定し、引継ぎの一問を決める](skills/intent-probe/references/handoff.md) |
| 機能名は出たが、その機能で解決するか分からない | [一条件だけ変え、二通りの予測と反証を作る](skills/intent-probe/references/contrast.md) |
| 誰に何を聞けば結論が変わるか分からない | [回答で判断が分かれる一問を選ぶ](skills/intent-probe/references/interview.md) |
| 人もAIも同じ要約を読んで賛成した | [先行結論を伏せ、原資料から再検討する](skills/intent-probe/references/review.md) |
| 回答者が訂正した。以前の合格を残せるか知りたい | [依存する判断と独立した証拠を分ける](skills/intent-probe/references/revision.md) |
| 聞き取りを重ね、どの根拠に頼っていたか追えない | [引用を照合し、一つの由来を外して影響を調べる](skills/intent-probe/references/records.md) |

## 全員が同じ間違いをしていたら

会場で来場者が迷わないようにしたい。担当者とAIは案内と出席簿を見比べ、全席が一致したと報告しました。ところが、どちらの資料も変更前の席次表から作られていました。

このとき、もう一人が同じ二枚を見比べても、当日の座席は分かりません。主催者が当日確定した記録を探します。それが独立した記録なら、席を移した人と、移していない人を一人ずつ選び、実際に渡した案内と照らします。**旧席と新しい席のどちらでも通る確認では、誤案内を見分けられません。**

席が正しく印刷されていても、入口からその席を探せるかは別に調べます。確定表が未入手なら、誤案内が起きたかどうかは未確認です。

## 使い方

[スキル本体](skills/intent-probe/SKILL.md) と同じフォルダーに設定とライセンスが入っています。Codex ではリポジトリを取得し、以下のように配置できます。既存の同名フォルダーがある場合は上書きせず内容を確認してください。

```powershell
git clone https://github.com/RNA4219/intent-probe.git
$base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$skills = Join-Path $base 'skills'
$target = Join-Path $skills 'intent-probe'
if (Test-Path -LiteralPath $target) { throw '同名のスキルが既にあります' }
New-Item -ItemType Directory -Force -Path $skills | Out-Null
Copy-Item -LiteralPath './intent-probe/skills/intent-probe' -Destination $target -Recurse
```

新しいセッションで `$intent-probe` に続けて、発言や業務記録、比較する仕様、検討したい範囲を渡してください。Codex 向けの設定で暗黙の呼び出しを無効にしています。他のエージェントでは呼び出し設定の扱いが異なるため、必要なときだけ本文を指定してください。

- 仕様しか分からない場合は、確認先と最初に聞く一問を示します。
- 顧客の回答を追加すると、支持された仮説や見直す前提を整理します。無回答は未確認のままです。
- 顧客への送信、仕様の書き換え、テスト実行、合否の確定は行いません。資料は利用するエージェントに渡してよい範囲に限ってください。

## 手元で確かめる

会話だけで利用できます。記録を照合したい場合は Python 3.10 以降で次を実行します。追加パッケージは不要です。以下はリポジトリのルートで実行する例です。

```sh
python -B skills/intent-probe/scripts/check_probe.py check skills/intent-probe/examples/before.json
python -B skills/intent-probe/scripts/check_probe.py trace skills/intent-probe/examples/before.json P1
python -B skills/intent-probe/scripts/check_probe.py without skills/intent-probe/examples/before.json meeting-04
python -B skills/intent-probe/scripts/check_probe.py diff skills/intent-probe/examples/before.json skills/intent-probe/examples/after.json
```

| コマンド | 例で分かること |
|---|---|
| `check` | 面談と転記が同じ情報源に由来する |
| `trace` | 比較場面 P1 から仮説 H1 と H2 を逆にたどると、両方が同じ面談に行き着く |
| `without` | 面談と転記を一緒に外したとき、どの根拠が残るか |
| `diff` | 回答の訂正で支店の判断など4項目が見直し候補に入り、本社の実測は外れる |

いずれも入力ファイルは変更しません。

検査できるのは記録された引用と依存関係です。発言の解釈や証拠の十分性は、人とエージェントが原資料で確認します。[形式と結果の読み方](skills/intent-probe/references/records.md)に、文字列だけでは見抜けない否定の切り落としの例もあります。

記録検査の回帰テストは `python -B -m unittest discover -s tests` で実行できます。スキルの応答は[別の15問](tests/scenarios.md)で試せます。質問の文言の一致だけで評価しないため、入力と判定観点を分けています。

## 背景とライセンス

初版で参考にした三つの手順に続き、[Tenstorrent の公開スキル集](https://github.com/tenstorrent/skills/tree/b054d3af0d0bcd15c628127399924cee17c32ae8)を調べました。80か所の SKILL.md のうち本文が同じ15組をまとめ、65種類から82件の手順を整理しました。原資料の役割、応用に残した条件、転用しなかった点は[手順と出典の一覧](docs/sankai.html)で確認できます。リポジトリを取得し、`docs/sankai.html` をブラウザで開いてください。本文と引用はオフラインでも読めます。

[吉藤尚生氏の講義](https://speakerdeck.com/lwisteria_tt/ai-pafomansu-enjiniaringu-no-saizensen?slide=40) と Tenstorrent の公開資料から、[条件を揃えた比較](https://github.com/tenstorrent/skills/blob/80095f456d74cd6166c8f8ce08f3f554648a69ac/plugins/tt-model-bringup/skills/optimize/SKILL.md#L464)、[独立した根拠の点検](https://github.com/tenstorrent/skills/blob/80095f456d74cd6166c8f8ce08f3f554648a69ac/plugins/tt-model-bringup/skills/stage-review/SKILL.md#L65)、[影響する範囲の再確認](https://github.com/tenstorrent/skills/blob/80095f456d74cd6166c8f8ce08f3f554648a69ac/plugins/tt-model-bringup/skills/model-bringup/SKILL.md#L93) を参考にしました。[sankai](https://github.com/RNA4219/sankai) で手順と前提を切り分け、顧客への問いを作る用途に日本語で独自に記述しています。

Tenstorrent とは独立したプロジェクトです。専用ハードウェアや外部のスキルは不要です。リンク先の原資料には各提供元の利用条件が適用されます。

このリポジトリは [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE) で公開しています。利用・再配布の際は除外条項を含むライセンス全文を確認してください。
