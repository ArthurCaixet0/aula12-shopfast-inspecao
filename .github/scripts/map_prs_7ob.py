import json
import unicodedata
from collections import defaultdict

def normalize(s):
    if not s: return ""
    s = str(s)
    s = unicodedata.normalize("NFD", s.lower().strip())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s

with open("/tmp/prs_7ob.json", "r") as f:
    prs = json.load(f)

students = []
with open("/tmp/students_7ob.txt", "r") as f:
    for line in f:
        if line.strip().startswith('('):
            parts = line.split('"')
            if len(parts) >= 5:
                students.append((parts[1], parts[3]))

pr_to_mat = {}

for pr in prs:
    text_to_search = f"{pr['headRefName']} {pr['title']} {pr.get('body', '')} "
    text_to_search = normalize(text_to_search)
    found_mat = None
    for _, mat in students:
        if mat in text_to_search:
            found_mat = mat
            break
    if not found_mat:
        for name, mat in students:
            norm_name = normalize(name).split()
            if len(norm_name) >= 2:
                if norm_name[0] in text_to_search and norm_name[-1] in text_to_search:
                    found_mat = mat
                    break
    pr_to_mat[pr['number']] = found_mat

student_prs = defaultdict(list)
for pr in prs:
    mat = pr_to_mat[pr['number']]
    if mat:
        student_prs[mat].append({"number": pr["number"], "login": pr["author"]["login"]})

print("STUDENTS = [")
for name, mat in students:
    prs_matched = student_prs.get(mat, [])
    login = prs_matched[0]["login"] if prs_matched else "UNKNOWN"
    pr1 = prs_matched[0]["number"] if len(prs_matched) > 0 else "None"
    pr2 = prs_matched[1]["number"] if len(prs_matched) > 1 else "None"
    print(f'    dict(name="{name}", matricula="{mat}", login="{login}", pratica11_pr={pr1}, lab11_pr={pr2}),')
print("]")
