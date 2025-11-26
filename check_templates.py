import os

project = os.path.abspath(".")
tpl = os.path.join(project, "templates")
expected = [
    "index.html",
    "login.html",
    "select_sim.html",
    "simulation.html",
    "student_dashboard.html",
    "admin_dashboard.html",
    "result_detail.html"
]

print("📁 templates folder:", tpl)
if not os.path.isdir(tpl):
    print("❌ templates folder NOT FOUND!")
else:
    files = sorted(os.listdir(tpl))
    print("\n✅ Found files:")
    for f in files:
        print("  -", f)
    print("\n🔎 Missing expected templates:")
    for e in expected:
        if e not in files:
            print("  -", e)
