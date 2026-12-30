"""Intent Probe の引用と依存関係をオフラインで照合する。Python 3.10 以上。"""
import argparse
from collections import defaultdict, deque
import json
from pathlib import Path
import re
import sys

ID = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}")
FACT = {"observation", "answer", "rule"}
INFERENCE = {"hypothesis", "scenario", "question", "assessment", "check"}
STATUS = {"supported", "refuted", "open", "conflict"}


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, "JSON のキーが重複しています")
        obj[key] = value
    return obj


def identifier(value):
    return isinstance(value, str) and bool(ID.fullmatch(value))


def fields(row, names, label):
    require(isinstance(row, dict) and row.keys() == set(names),
            f"{label} の項目を確認してください。必要な項目は {', '.join(names)} です")
    for key in names:
        if key != "uses":
            require(isinstance(row[key], str) and row[key].strip(),
                    f"{label} の {key} には空でない文字列が必要です")


def load(path):
    try:
        obj = json.loads(Path(path).read_text(encoding="utf-8-sig"),
                         object_pairs_hook=unique)
    except json.JSONDecodeError as error:
        raise Invalid(f"JSON の {error.lineno} 行 {error.colno} 列を確認してください") from None
    except (OSError, UnicodeError, RecursionError):
        raise Invalid("指定されたファイルを UTF-8 の JSON として読めません") from None
    return validate(obj)


def validate(doc):
    require(isinstance(doc, dict) and set(doc) == {"case", "sources", "items"},
            "case、sources、items が必要です")
    require(identifier(doc["case"]), "case の識別子が不正です")
    sources, items = doc["sources"], doc["items"]
    for group, label in ((sources, "sources"), (items, "items")):
        require(isinstance(group, dict) and group, f"{label} が空または不正です")
        require(all(identifier(k) for k in group), f"{label} の識別子が不正です")
    require(not sources.keys() & items.keys(), "資料と項目の識別子が重複しています")
    for sid, source in sources.items():
        fields(source, ["origin", "rev", "by", "text"], sid)
        require(identifier(source["origin"]), f"{sid} の origin が不正です")

    # ノードは出典ごとにまとめず、引用・主張ごとに残す。
    edges = defaultdict(set)
    degree = {}
    origins = {}
    warnings = []
    for key, item in items.items():
        require(isinstance(item, dict) and isinstance(item.get("kind"), str),
                f"{key} に kind が必要です")
        kind = item["kind"]
        if kind in FACT:
            fields(item, ["kind", "source", "quote"], key)
            sid = item["source"]
            require(sid in sources, f"{key} の出典が見つかりません")
            text, quote = sources[sid]["text"], item["quote"]
            pos = text.find(quote)
            require(pos >= 0, f"{key} の引用が {sid} の本文にありません")
            require(text.find(quote, pos + 1) < 0,
                    f"{key} の引用位置が複数あります。前後を含めてください")
            edges[sid].add(key)
            origins[key] = {sources[sid]["origin"]}
            degree[key] = 0
            continue
        require(kind in INFERENCE, f"{key} の kind が未定義です")
        names = ["kind", "text", "uses"]
        if kind == "assessment":
            names += ["status", "scope"]
        if kind == "hypothesis":
            names += ["against"]
        fields(item, names, key)
        deps = item["uses"]
        require(isinstance(deps, list) and deps and all(identifier(d) for d in deps),
                f"{key} の uses に参照先を指定してください")
        require(len(deps) == len(set(deps)), f"{key} の uses が重複しています")
        require(all(d in items for d in deps), f"{key} の参照先が見つかりません")
        if kind == "assessment":
            require(item["status"] in STATUS, f"{key} の status が不正です")
        for dep in deps:
            edges[dep].add(key)
        degree[key] = len(deps)

    # 同じ出所の別文書を独立した観測として数えない。
    queue = deque(sorted(k for k in items if not degree[k]))
    visited = 0
    leaves = {}
    for_check = []
    while queue:
        key = queue.popleft()
        visited += 1
        item = items[key]
        if key in origins:
            leaves[key] = {key}
        else:
            deps = item["uses"]
            leaves[key] = set().union(*(leaves[d] for d in deps))
            origins[key] = set().union(*(origins[d] for d in deps))
            kinds = {items[d]["kind"] for d in leaves[key]}
            if item["kind"] == "hypothesis":
                require(bool(kinds & {"answer", "observation"}),
                        f"{key} は仕様だけから目的を推測しています")
            if item["kind"] == "assessment":
                for_check.append(key)
                require(any(items[d]["kind"] == "hypothesis" for d in deps),
                        f"{key} に検討した仮説の直接参照がありません")
                if item["status"] != "open":
                    require(any(items[d]["kind"] in {"answer", "observation"} for d in deps),
                            f"{key} に回答または観測の直接参照がありません")
        for child in sorted(edges.get(key, ())):
            degree[child] -= 1
            if degree[child] == 0:
                queue.append(child)
    require(visited == len(items), "項目の参照が循環しています")

    for key in sorted(items):
        if items[key]["kind"] not in {"hypothesis", "assessment"}:
            continue
        groups = defaultdict(set)
        for leaf in leaves[key]:
            sid = items[leaf]["source"]
            groups[sources[sid]["origin"]].add(sid)
        common = sorted(k for k, ids in groups.items() if len(ids) > 1)
        if common:
            warnings.append({"id": key, "shared_origin": common})
    for key in sorted(for_check):
        deps = items[key]["uses"]
        earlier = set().union(*(origins[d] for d in deps if items[d]["kind"] == "hypothesis"))
        # 別の仕様や提案を参照しても、回答・観測の由来は増えない。
        observations = set().union(*(origins[d] for d in deps
                                     if items[d]["kind"] in {"answer", "observation"}))
        if items[key]["status"] != "open" and not (observations - earlier):
            warnings.append({"id": key, "no_new_origin": True})
    return doc, edges, origins, warnings


def affected(edges, starts):
    """戻り先を一度だけ訪れ、複数経路から到達した理由をすべて残す。"""
    seen = set(starts)
    queue = deque(sorted(seen))
    why = defaultdict(set)
    while queue:
        entry = queue.popleft()
        for child in sorted(edges.get(entry, ())):
            why[child].add(entry)
            if child not in seen:
                seen.add(child)
                queue.append(child)
    return {k: sorted(why[k]) for k in sorted(why)}


def report(parsed):
    doc, _, origins, warnings = parsed
    return {"case": doc["case"], "structure": "ok", "warnings": warnings,
            "origins": {k: sorted(origins[k]) for k in sorted(origins)},
            "meaning": "not_evaluated"}


def compare(before, after):
    old, old_edges, _, _ = before
    new, new_edges, _, _ = after
    require(old["case"] == new["case"], "別案件の比較はできません")
    a, b = old["sources"] | old["items"], new["sources"] | new["items"]
    changed = set()
    for k in a.keys() & b.keys():
        require(a[k].get("kind") == b[k].get("kind"), f"{k} の種別が変わりました。新しい ID を使ってください")
        if a[k] != b[k]:
            changed.add(k)
    added, removed = b.keys() - a.keys(), a.keys() - b.keys()
    old_hits = affected(old_edges, changed | removed)
    new_hits = affected(new_edges, changed | added)
    review = (changed | added | set(old_hits) | set(new_hits)) & new["items"].keys()
    return {"case": old["case"], "added": sorted(added), "removed": sorted(removed),
            "changed": sorted(changed), "before": old_hits, "after": new_hits,
            "review": sorted(review), "outside": sorted(new["items"].keys() - review),
            "before_warnings": before[3], "after_warnings": after[3],
            "meaning": "not_evaluated"}


def without(parsed, origin):
    doc, edges, roots, _ = parsed
    starts = {k for k, s in doc["sources"].items() if s["origin"] == origin}
    require(starts, "指定した由来はありません")
    hits = affected(edges, starts)
    return {"case": doc["case"], "excluded_sources": sorted(starts), "paths": hits,
            "remaining_origins": {k: sorted(roots[k] - {origin}) for k in hits},
            "meaning": "not_evaluated"}


def trace(parsed, target):
    """一つの判断から原資料へ戻り、途中で合流する参照も残す。"""
    doc, _, origins, warnings = parsed
    items = doc["items"]
    require(identifier(target) and target in items, "調べる項目 ID が見つかりません")
    pending = [target]
    links = {}
    sources = defaultdict(set)
    unresolved = {}
    while pending:
        key = pending.pop()
        if key in links:
            continue
        item = items[key]
        if item["kind"] in FACT:
            sid = item["source"]
            sources[doc["sources"][sid]["origin"]].add(sid)
            links[key] = [sid]
        else:
            links[key] = sorted(item["uses"])
            pending.extend(links[key])
            if item["kind"] == "assessment" and item["status"] in {"open", "conflict"}:
                unresolved[key] = item["status"]

    # 同じ出所が別の枝に現れるとき、枝の数を独立した裏付けの数としない。
    branches = defaultdict(list)
    for key in sorted(items[target].get("uses", [])):
        for origin in origins[key]:
            branches[origin].append(key)
    return {"case": doc["case"], "target": target,
            "links": dict(sorted(links.items())),
            "sources_by_origin": {k: sorted(v) for k, v in sorted(sources.items())},
            "shared_branches": {k: v for k, v in sorted(branches.items()) if len(v) > 1},
            "unresolved": dict(sorted(unresolved.items())),
            "warnings": [w for w in warnings if w["id"] in links],
            "meaning": "not_evaluated"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="引用・参照の照合").add_argument("file")
    diff = sub.add_parser("diff", help="変更前後の影響候補")
    diff.add_argument("file")
    diff.add_argument("after")
    drop = sub.add_parser("without", help="一つの由来を除いたときに残る根拠")
    drop.add_argument("file")
    drop.add_argument("origin")
    back = sub.add_parser("trace", help="一つの項目から原資料・未解決の判断を逆にたどる")
    back.add_argument("file")
    back.add_argument("item")
    args = parser.parse_args()
    try:
        current = load(args.file)
        if args.command == "diff":
            result = compare(current, load(args.after))
        elif args.command == "without":
            result = without(current, args.origin)
        elif args.command == "trace":
            result = trace(current, args.item)
        else:
            result = report(current)
    except Invalid as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=True), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
