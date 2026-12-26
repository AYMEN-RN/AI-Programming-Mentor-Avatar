import ast
import hashlib
import os
import random
import re
from collections import defaultdict

import pandas as pd
from datasets import load_dataset

SEED = 42

LABELS = {
    0: "clean",
    1: "syntax_error",
    2: "name_error",
    3: "type_error",
    4: "index_key_error",
    5: "logic_bug",
}
LABEL_TO_ID = {v: k for k, v in LABELS.items()}


def print_cuda_status() -> None:
    print("=== Vérification CUDA ===")
    try:
        import torch
        cuda_available = torch.cuda.is_available()
        print(f"PyTorch         : {torch.__version__}")
        print(f"Build CUDA      : {torch.version.cuda}")
        print(f"CUDA disponible : {cuda_available}")
        if cuda_available:
            props = torch.cuda.get_device_properties(0)
            print(f"GPU             : {torch.cuda.get_device_name(0)}")
            print(f"VRAM            : {props.total_memory / (1024 ** 3):.2f} GB")
            print(f"Capacité compute: {props.major}.{props.minor}")
        else:
            print("[Avertissement] CUDA indisponible : réinstaller torch cu124.")
    except Exception as e:
        print(f"[Avertissement] Vérification CUDA impossible : {e}")


def is_valid_python(code: str) -> bool:
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


def strip_docstrings_sometimes(code: str, rng: random.Random) -> str:
    if rng.random() < 0.5:
        code = re.sub(r'^\s*("""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\')\s*\n?', "", code, flags=re.MULTILINE)
    return code.strip()


def clean_source_function(code: str) -> str | None:
    if not code or not isinstance(code, str):
        return None
    code = code.replace("\r\n", "\n").strip()
    lines = code.splitlines()
    if len(lines) < 4 or len(lines) > 38 or len(code) > 1600:
        return None
    if "def " not in code:
        return None
    if not is_valid_python(code):
        return None
    # Keep functions only (exclude giant classes/scripts)
    try:
        tree = ast.parse(code)
        if not any(isinstance(n, ast.FunctionDef) for n in tree.body):
            return None
    except Exception:
        return None
    return code


def load_clean_functions(max_csn: int = 5500) -> list[dict]:
    funcs = []
    seen_code = set()

    def add_func(code: str, source: str):
        cleaned = clean_source_function(code)
        if cleaned and cleaned not in seen_code:
            seen_code.add(cleaned)
            funcs.append({"code": cleaned, "source": source})

    print("Chargement de google-research-datasets/mbpp...")
    try:
        mbpp = load_dataset("google-research-datasets/mbpp", "full")
        for split in mbpp.keys():
            for row in mbpp[split]:
                add_func(row.get("code", ""), "mbpp")
    except Exception as e:
        print(f"[Avertissement] MBPP non chargé: {e}")

    print("Chargement de openai/openai_humaneval...")
    try:
        he = load_dataset("openai/openai_humaneval", split="test")
        for row in he:
            full_code = (row.get("prompt", "") + row.get("canonical_solution", "")).strip()
            add_func(full_code, "humaneval")
    except Exception as e:
        print(f"[Avertissement] HumanEval non chargé: {e}")

    print(f"Chargement en streaming de {max_csn} fonctions depuis Nan-Do/code-search-net-python...")
    try:
        csn = load_dataset("Nan-Do/code-search-net-python", split="train", streaming=True)
        count = 0
        for row in csn:
            raw = row.get("code") or row.get("func_code_string") or ""
            before = len(funcs)
            add_func(raw, "codesearchnet")
            if len(funcs) > before:
                count += 1
            if count >= max_csn:
                break
    except Exception as e:
        print(f"[Avertissement] CodeSearchNet non chargé: {e}")

    print(f"Total fonctions Python saines uniques collectées : {len(funcs)}")
    return funcs


# ---------- Générateurs de défauts réalistes ----------

def mutate_syntax_error(code: str, rng: random.Random):
    lines = code.splitlines()
    candidates = []

    # 1. Oubli de ':' sur def / if / for / while / else
    for i, line in enumerate(lines):
        s = line.rstrip()
        if re.match(r"^\s*(def|if|elif|else|for|while|try|except)\b.*:\s*$", s):
            new_lines = lines.copy()
            new_lines[i] = s[:-1]
            candidates.append(("\n".join(new_lines), "missing_colon"))

    # 2. '=' au lieu de '==' dans if/elif/while
    for i, line in enumerate(lines):
        if re.search(r"^\s*(if|elif|while)\b.*==", line):
            new_lines = lines.copy()
            new_lines[i] = line.replace("==", "=", 1)
            candidates.append(("\n".join(new_lines), "assign_in_condition"))

    # 3. Parenthèse ouvrante non fermée
    for i, line in enumerate(lines):
        if ")" in line and not line.lstrip().startswith("#"):
            idx = line.rfind(")")
            new_lines = lines.copy()
            new_lines[i] = line[:idx] + line[idx + 1:]
            candidates.append(("\n".join(new_lines), "unclosed_paren"))

    # 4. Mauvaise indentation
    for i in range(1, len(lines)):
        if lines[i].startswith("    ") and not lines[i].lstrip().startswith("#"):
            new_lines = lines.copy()
            new_lines[i] = lines[i][4:]
            candidates.append(("\n".join(new_lines), "indentation_error"))

    rng.shuffle(candidates)
    for cand, subtype in candidates:
        # Une erreur de syntaxe DOIT échouer à ast.parse()
        if cand != code and not is_valid_python(cand):
            return cand, subtype
    return None


def mutate_name_error(code: str, rng: random.Random):
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None

    lines = code.splitlines()
    candidates = []

    # Récupérer noms utilisés (Load)
    assigned_names = set()
    used_names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            if isinstance(node.ctx, ast.Store):
                assigned_names.add(node.id)
            elif isinstance(node.ctx, ast.Load):
                used_names.add(node.id)
        elif isinstance(node, ast.arg):
            assigned_names.add(node.arg)

    # 1. Faute de frappe sur une variable utilisée (suppression d'une lettre ou suffixe)
    target_vars = [v for v in assigned_names & used_names if len(v) >= 4]
    for var in target_vars:
        typo = var[:-1] if len(var) > 4 else var + "x"
        if typo in assigned_names:
            continue
        for i in range(1, len(lines)):
            if re.search(rf"\b{re.escape(var)}\b", lines[i]) and "=" not in lines[i].split("#")[0].split(var)[0]:
                new_lines = lines.copy()
                new_lines[i] = re.sub(rf"\b{re.escape(var)}\b", typo, lines[i], count=1)
                candidates.append(("\n".join(new_lines), "variable_typo"))
                break

    # 2. Suppression de l'initialisation d'une variable locale avant usage
    for var in assigned_names & used_names:
        init_idxs = [i for i, l in enumerate(lines) if re.match(rf"^\s*{re.escape(var)}\s*=\s*[^=]", l)]
        use_idxs = [i for i, l in enumerate(lines) if re.search(rf"\b{re.escape(var)}\b", l)]
        if len(init_idxs) == 1 and len(use_idxs) >= 2 and init_idxs[0] < use_idxs[-1]:
            new_lines = lines.copy()
            new_lines.pop(init_idxs[0])
            candidates.append(("\n".join(new_lines), "uninitialized_var"))

    # 3. Built-in mal orthographié
    for builtin_ok, builtin_bad in [("len(", "lenght("), ("range(", "rang("), ("append(", "apend(")]:
        if builtin_ok in code:
            candidates.append((code.replace(builtin_ok, builtin_bad, 1), "misspelled_builtin"))

    rng.shuffle(candidates)
    for cand, subtype in candidates:
        # Un NameError doit rester syntaxiquement valide
        if cand != code and is_valid_python(cand):
            return cand, subtype
    return None


def mutate_type_error(code: str, rng: random.Random):
    lines = code.splitlines()
    candidates = []

    # 1. 'for x in len(arr):' au lieu de 'for x in range(len(arr)):'
    for i, line in enumerate(lines):
        if "range(len(" in line:
            new_line = re.sub(r"range\((len\([^)]+\))\)", r"\1", line)
            if new_line != line:
                new_lines = lines.copy()
                new_lines[i] = new_line
                candidates.append(("\n".join(new_lines), "iterate_over_int"))

    # 1bis. 'for x in range(n):' -> 'for x in n:' (int non itérable)
    for i, line in enumerate(lines):
        m = re.search(r"^(\s*for\s+[A-Za-z_]\w*\s+in\s+)range\(([^()]+)\)(\s*:)", line)
        if m:
            args = [a.strip() for a in m.group(2).split(",")]
            iterable = args[-1]
            if re.fullmatch(r"[A-Za-z_]\w*|\d+", iterable):
                new_lines = lines.copy()
                new_lines[i] = line[:m.start()] + m.group(1) + iterable + m.group(3) + line[m.end():]
                candidates.append(("\n".join(new_lines), "iterate_over_int"))

    # 2. Concaténation str + int ou int + str
    for i, line in enumerate(lines):
        if re.search(r"\breturn\s+[a-zA-Z_]\w*\s*$", line):
            var = line.strip().split()[-1]
            new_lines = lines.copy()
            new_lines[i] = line.replace(f"return {var}", f'return "Result: " + {var}')
            candidates.append(("\n".join(new_lines), "str_plus_non_str"))
        elif re.search(r"\+\s*1\b", line) and not line.lstrip().startswith("#"):
            new_lines = lines.copy()
            new_lines[i] = re.sub(r"\+\s*1\b", '+ "1"', line, count=1)
            candidates.append(("\n".join(new_lines), "add_int_and_str"))

    # 3. len() sur un entier
    for i, line in enumerate(lines):
        if re.search(r"\blen\(([a-zA-Z_]\w*)\)", line) and "len(int(" not in line:
            new_lines = lines.copy()
            new_lines[i] = re.sub(r"\blen\(([a-zA-Z_]\w*)\)", r"len(int(\1))", line, count=1)
            candidates.append(("\n".join(new_lines), "len_of_int"))

    # 4. range(str(...))
    for i, line in enumerate(lines):
        if re.search(r"\brange\(([^,)]+)\)", line) and "range(str(" not in line:
            new_lines = lines.copy()
            new_lines[i] = re.sub(r"\brange\(([^,)]+)\)", r"range(str(\1))", line, count=1)
            candidates.append(("\n".join(new_lines), "range_with_str"))

    # 5. Suppression de str(...) dans une concaténation / expression
    for i, line in enumerate(lines):
        m = re.search(r"\bstr\(([^()]+)\)", line)
        if m:
            new_lines = lines.copy()
            new_lines[i] = line[:m.start()] + m.group(1) + line[m.end():]
            candidates.append(("\n".join(new_lines), "remove_str_cast"))

    rng.shuffle(candidates)
    for cand, subtype in candidates:
        if cand != code and is_valid_python(cand):
            return cand, subtype
    return None


def mutate_index_key_error(code: str, rng: random.Random):
    lines = code.splitlines()
    candidates = []

    # 1. range(len(x)) -> range(len(x) + 1)
    for i, line in enumerate(lines):
        if re.search(r"range\(\s*len\(([^)]+)\)\s*\)", line):
            new_lines = lines.copy()
            new_lines[i] = re.sub(r"range\(\s*len\(([^)]+)\)\s*\)", r"range(len(\1) + 1)", line, count=1)
            candidates.append(("\n".join(new_lines), "range_len_plus_one"))

    # 2. arr[-1] / arr[0] -> arr[len(arr)] (IndexError)
    for i, line in enumerate(lines):
        for m in re.finditer(r"\b([a-zA-Z_]\w*)\[(?:-1|0)\]", line):
            var = m.group(1)
            new_lines = lines.copy()
            new_lines[i] = line[:m.start()] + f"{var}[len({var})]" + line[m.end():]
            candidates.append(("\n".join(new_lines), "index_equal_len"))
            break

    # 3. arr[var] -> arr[var + 1] (IndexError sur le dernier élément)
    for i, line in enumerate(lines):
        m = re.search(r"\b([a-zA-Z_]\w*)\[([a-zA-Z_]\w*)\]", line)
        if m and m.group(2) not in {"len", "str", "int", "range", "True", "False", "None"}:
            arr, idx = m.group(1), m.group(2)
            new_lines = lines.copy()
            new_lines[i] = line[:m.start()] + f"{arr}[{idx} + 1]" + line[m.end():]
            candidates.append(("\n".join(new_lines), "index_var_plus_one"))

    # 4. while i < len(...) -> while i <= len(...) (IndexError)
    for i, line in enumerate(lines):
        m = re.search(r"^(\s*while\s+.+?)\s*<\s*(len\([^)]+\)\s*:)", line)
        if m:
            new_lines = lines.copy()
            new_lines[i] = line[:m.start()] + m.group(1) + " <= " + m.group(2) + line[m.end():]
            candidates.append(("\n".join(new_lines), "while_le_len"))

    # 5. Accès direct sur dict d.get(k) -> d[k] (KeyError si clé absente)
    for i, line in enumerate(lines):
        m = re.search(r"\b([a-zA-Z_]\w*)\.get\(([^,)]+)(?:,\s*[^)]+)?\)", line)
        if m:
            d, k = m.group(1), m.group(2)
            new_lines = lines.copy()
            new_lines[i] = line[:m.start()] + f"{d}[{k}]" + line[m.end():]
            candidates.append(("\n".join(new_lines), "unsafe_dict_lookup"))

    # 6. Clé littérale de dict remplacée par une clé inexistante
    for i, line in enumerate(lines):
        m = re.search(r"\b([a-zA-Z_]\w*)\[(['\"])([^'\"]+)\2\]", line)
        if m:
            d, quote, key = m.group(1), m.group(2), m.group(3)
            missing_key = f"{key}_missing"
            while missing_key in code:
                missing_key += "_x"
            new_lines = lines.copy()
            new_lines[i] = line[:m.start()] + f"{d}[{quote}{missing_key}{quote}]" + line[m.end():]
            candidates.append(("\n".join(new_lines), "missing_dict_key"))

    # 7. Accès à une liste potentiellement vide avant remplissage
    for i, line in enumerate(lines):
        m = re.match(r"^(\s*)([a-zA-Z_]\w*)\s*=\s*\[\]\s*$", line)
        if m:
            indent, var = m.group(1), m.group(2)
            new_lines = lines.copy()
            new_lines.insert(i + 1, f"{indent}first_item = {var}[0]")
            candidates.append(("\n".join(new_lines), "empty_list_index"))

    rng.shuffle(candidates)
    for cand, subtype in candidates:
        if cand != code and is_valid_python(cand):
            return cand, subtype
    return None


def mutate_logic_bug(code: str, rng: random.Random):
    lines = code.splitlines()
    candidates = []

    # 1. Inversion opérateur de comparaison (< <-> <=, > <-> >=, == <-> !=)
    op_swaps = [(" <= ", " < "), (" < ", " <= "), (" >= ", " > "), (" > ", " >= "), (" == ", " != "), (" != ", " == ")]
    for i, line in enumerate(lines):
        if line.lstrip().startswith("#"):
            continue
        for old_op, new_op in op_swaps:
            if old_op in line:
                new_lines = lines.copy()
                new_lines[i] = line.replace(old_op, new_op, 1)
                candidates.append(("\n".join(new_lines), "wrong_comparison_op"))
                break

    # 2. Return prématuré à l'intérieur d'une boucle (indentation augmentée)
    for i in range(1, len(lines)):
        if lines[i].lstrip().startswith("return ") and lines[i - 1].startswith("    "):
            prev_indent = len(lines[i - 1]) - len(lines[i - 1].lstrip())
            curr_indent = len(lines[i]) - len(lines[i].lstrip())
            if prev_indent > curr_indent and any(k in lines[j] for j in range(max(0, i - 5), i) for k in ("for ", "while ")):
                new_lines = lines.copy()
                new_lines[i] = (" " * prev_indent) + lines[i].lstrip()
                candidates.append(("\n".join(new_lines), "premature_return_in_loop"))

    # 3. += remplacé par = (perte d'accumulation)
    for i, line in enumerate(lines):
        if " += " in line:
            new_lines = lines.copy()
            new_lines[i] = line.replace(" += ", " = ", 1)
            candidates.append(("\n".join(new_lines), "overwrite_instead_of_accumulate"))

    # 4. Mauvais opérateur arithmétique (+ <-> -) ou (// <-> /)
    for i, line in enumerate(lines):
        if line.lstrip().startswith("#"):
            continue
        if " + " in line and "return" in line:
            new_lines = lines.copy()
            new_lines[i] = line.replace(" + ", " - ", 1)
            candidates.append(("\n".join(new_lines), "wrong_arithmetic_op"))
        elif " // " in line:
            new_lines = lines.copy()
            new_lines[i] = line.replace(" // ", " / ", 1)
            candidates.append(("\n".join(new_lines), "float_div_instead_of_floor"))

    # 5. return True <-> return False
    for i, line in enumerate(lines):
        if re.match(r"^\s*return\s+True\s*$", line):
            new_lines = lines.copy()
            new_lines[i] = line.replace("True", "False")
            candidates.append(("\n".join(new_lines), "inverted_boolean_return"))
        elif re.match(r"^\s*return\s+False\s*$", line):
            new_lines = lines.copy()
            new_lines[i] = line.replace("False", "True")
            candidates.append(("\n".join(new_lines), "inverted_boolean_return"))

    rng.shuffle(candidates)
    for cand, subtype in candidates:
        if cand != code and is_valid_python(cand):
            return cand, subtype
    return None


MUTATORS = {
    "syntax_error": mutate_syntax_error,
    "name_error": mutate_name_error,
    "type_error": mutate_type_error,
    "index_key_error": mutate_index_key_error,
    "logic_bug": mutate_logic_bug,
}


def make_func_id(source_code: str) -> str:
    digest = hashlib.sha1(source_code.encode("utf-8")).hexdigest()[:12]
    return f"func_{digest}"


def generate_split_rows(funcs: list[dict], split_name: str, rng: random.Random, target_per_class: int) -> pd.DataFrame:
    buckets = defaultdict(list)
    used_codes = set()

    for func_idx, item in enumerate(funcs):
        func_id = make_func_id(item["code"])
        clean_code = strip_docstrings_sometimes(item["code"], rng)

        if clean_code not in used_codes and is_valid_python(clean_code):
            buckets["clean"].append({
                "func_id": func_id,
                "code": clean_code,
                "label_id": LABEL_TO_ID["clean"],
                "label": "clean",
                "subtype": "clean",
                "source": item["source"],
            })
            used_codes.add(clean_code)

        # Prioriser les classes de défauts les plus rares (count croissant)
        defect_classes = sorted(MUTATORS.keys(), key=lambda lbl: len(buckets[lbl]))
        # Générer jusqu'à 2 classes d'erreurs différentes par fonction source pour diversifier
        added_for_func = 0
        for label_name in defect_classes:
            if len(buckets[label_name]) >= int(target_per_class * 1.4):
                continue
            res = MUTATORS[label_name](clean_code, rng)
            if res is not None:
                mutated_code, subtype = res
                if mutated_code not in used_codes:
                    buckets[label_name].append({
                        "func_id": func_id,
                        "code": mutated_code,
                        "label_id": LABEL_TO_ID[label_name],
                        "label": label_name,
                        "subtype": subtype,
                        "source": item["source"],
                    })
                    used_codes.add(mutated_code)
                    added_for_func += 1
                    if added_for_func >= 2:
                        break

    # Équilibrage par classe
    min_count = min(len(buckets[lbl]) for lbl in LABELS.values())
    cap = min(target_per_class, min_count) if min_count > 0 else 0
    print(f"[{split_name}] Disponibles avant équilibrage: " + ", ".join(f"{k}={len(buckets[k])}" for k in LABELS.values()))
    print(f"[{split_name}] Cap d'équilibrage: {cap} par classe")

    rows = []
    for lbl in LABELS.values():
        sample = buckets[lbl].copy()
        rng.shuffle(sample)
        rows.extend(sample[:cap])

    rng.shuffle(rows)
    df = pd.DataFrame(rows)
    df.insert(0, "id", [f"{split_name}_{i}" for i in range(len(df))])
    return df


def verify_no_leak(train_df: pd.DataFrame, val_df: pd.DataFrame, test_df: pd.DataFrame) -> None:
    splits = {"train": train_df, "val": val_df, "test": test_df}
    names = list(splits.keys())
    print("\n=== Vérification anti-fuite ===")
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a_name, b_name = names[i], names[j]
            a, b = splits[a_name], splits[b_name]
            code_overlap = set(a["code"]).intersection(set(b["code"]))
            func_overlap = set(a["func_id"]).intersection(set(b["func_id"]))
            assert not code_overlap, (
                f"Fuite de code entre {a_name} et {b_name}: {len(code_overlap)} doublon(s)"
            )
            assert not func_overlap, (
                f"Fuite de func_id entre {a_name} et {b_name}: {len(func_overlap)} doublon(s)"
            )
            print(
                f"{a_name} <-> {b_name} : "
                f"code_overlap={len(code_overlap)}, func_id_overlap={len(func_overlap)} -> OK"
            )
    print("Aucune fuite de code ni de func_id entre train, val et test.")


def main():
    rng = random.Random(SEED)
    os.makedirs("data/processed", exist_ok=True)

    print_cuda_status()

    funcs = load_clean_functions(max_csn=5500)
    rng.shuffle(funcs)

    n = len(funcs)
    n_train = int(0.70 * n)
    n_val = int(0.15 * n)

    train_funcs = funcs[:n_train]
    val_funcs = funcs[n_train:n_train + n_val]
    test_funcs = funcs[n_train + n_val:]

    print(f"\nSplit fonctions sources -> train={len(train_funcs)}, val={len(val_funcs)}, test={len(test_funcs)}")
    assert not (set(make_func_id(f["code"]) for f in train_funcs) & set(make_func_id(f["code"]) for f in val_funcs))
    assert not (set(make_func_id(f["code"]) for f in train_funcs) & set(make_func_id(f["code"]) for f in test_funcs))
    assert not (set(make_func_id(f["code"]) for f in val_funcs) & set(make_func_id(f["code"]) for f in test_funcs))

    train_df = generate_split_rows(train_funcs, "train", rng, target_per_class=650)
    val_df = generate_split_rows(val_funcs, "val", rng, target_per_class=140)
    test_df = generate_split_rows(test_funcs, "test", rng, target_per_class=140)

    # Sécurité anti-fuite exacte entre splits
    train_codes = set(train_df["code"])
    val_df = val_df[~val_df["code"].isin(train_codes)]
    test_df = test_df[~test_df["code"].isin(train_codes | set(val_df["code"]))]
    train_df = train_df.reset_index(drop=True)
    val_df = val_df.reset_index(drop=True)
    test_df = test_df.reset_index(drop=True)

    verify_no_leak(train_df, val_df, test_df)

    train_df.to_csv("data/processed/train.csv", index=False, encoding="utf-8")
    val_df.to_csv("data/processed/val.csv", index=False, encoding="utf-8")
    test_df.to_csv("data/processed/test.csv", index=False, encoding="utf-8")

    print("\n=== Dataset généré avec succès ===")
    for name, d in [("train", train_df), ("val", val_df), ("test", test_df)]:
        print(f"\n{name.upper()} ({len(d)} lignes) :")
        print(d["label"].value_counts().to_string())


if __name__ == "__main__":
    main()
