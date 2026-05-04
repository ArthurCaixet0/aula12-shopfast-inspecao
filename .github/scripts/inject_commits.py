import re
with open("scripts/grade_batch_7ob.py", "r") as f:
    text = f.read()

# Add json import
text = re.sub(r'import sys', 'import sys\nimport json', text)

helper = """
def check_commits_count(pr_number, res):
    cmd = f"gh pr view {pr_number}  --repo UniCode-UniEvangelica/2026-2-unievangelica-payments-7ob --json commits"
    res_cmd = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    try:
        commits = json.loads(res_cmd.stdout).get("commits", [])
        if len(commits) != 2:
            res["issues"].append(f"Atenção: Requisito de 2 commits NÃO ENCONTRADO na branch - O aluno submeteu {len(commits)} commits neste PR.")
        else:
            res["issues"].append(f"Validação: Requisito de 2 commits atingido com sucesso.")
    except Exception as e:
        pass
"""

text = re.sub(r'def _env\(\):', helper + '\n\ndef _env():', text)

# Inject into grade_pratica11
p11_injection = """
    ok, err = checkout_pr(pr_number)
    check_commits_count(pr_number, res)
"""
text = re.sub(r'\n    ok, err = checkout_pr\(pr_number\)', p11_injection, text)

# Inject into grade_lab11
lab_injection = """
    ok, err = checkout_pr(pr_number)
    check_commits_count(pr_number, res)
"""
text = re.sub(r'\n    ok, err = checkout_pr\(pr_number\)', lab_injection, text)

with open("scripts/grade_batch_7ob.py", "w") as f:
    f.write(text)
