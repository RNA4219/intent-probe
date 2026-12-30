# Intent Probe

**仕様どおりに動いても、顧客がまだ困る場面はあるか。**

顧客の発言と仕様を読み、目的について二通りの解釈が分かれる場面を探すエージェントスキルです。要求を決める前のヒアリングや、テスト設計のレビューで使います。

## 例　領収書の一括ダウンロード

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

## 背景とライセンス

[吉藤尚生氏の講義](https://speakerdeck.com/lwisteria_tt/ai-pafomansu-enjiniaringu-no-saizensen?slide=40) と Tenstorrent の公開資料から、[条件を揃えた比較](https://github.com/tenstorrent/skills/blob/80095f456d74cd6166c8f8ce08f3f554648a69ac/plugins/tt-model-bringup/skills/optimize/SKILL.md#L464)、[独立した根拠の点検](https://github.com/tenstorrent/skills/blob/80095f456d74cd6166c8f8ce08f3f554648a69ac/plugins/tt-model-bringup/skills/stage-review/SKILL.md#L65)、[影響する範囲の再確認](https://github.com/tenstorrent/skills/blob/80095f456d74cd6166c8f8ce08f3f554648a69ac/plugins/tt-model-bringup/skills/model-bringup/SKILL.md#L93) を参考にしました。[sankai](https://github.com/RNA4219/sankai) で手順と前提を切り分け、顧客への問いを作る用途に日本語で独自に記述しています。

Tenstorrent とは独立したプロジェクトです。専用ハードウェアや外部のスキルは不要です。リンク先の原資料には各提供元の利用条件が適用されます。

このリポジトリは [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE) で公開しています。利用・再配布の際は除外条項を含むライセンス全文を確認してください。
