"""One command to set up and launch Viewproof on fully synthetic demo data.

    python start.py              # first time: generates the demo panel (~1 min), builds the app tables, starts the app
    python start.py --rebuild    # regenerate the data and rebuild everything
    python start.py --no-launch  # set up only
    python start.py --homes 60000  # a bigger synthetic panel

Everything stays in this folder (data/ and app/data/, both git-ignored)."""
import argparse, os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
DB = os.path.join(DATA, "panel.duckdb")
OUT = os.path.join(DATA, "analysis")
APP_DB = os.path.join(ROOT, "app", "data", "app.duckdb")
PY = sys.executable


def say(msg):
    print(f"\n==> {msg}", flush=True)


def run(args, cwd, env=None):
    r = subprocess.run(args, cwd=cwd, env={**os.environ, **(env or {})})
    if r.returncode != 0:
        sys.exit(f"Step failed: {' '.join(args)}")


def build(homes):
    import duckdb
    say(f"Generating a synthetic panel of {homes:,} households (demo_data/generate.py)")
    run([PY, os.path.join(ROOT, "demo_data", "generate.py"), "--homes", str(homes), "--out", DATA], cwd=ROOT)
    say("Building the analysis database (data/panel.duckdb)")
    if os.path.exists(DB):
        os.remove(DB)
    here = os.getcwd()
    os.chdir(DATA)  # the views use paths relative to the data folder
    try:
        con = duckdb.connect(DB)
        con.execute("create view viewing as select * from read_parquet('viewership/parquet/*.parquet')")
        con.execute("create view demographics as select * from read_parquet('demographics/parquet/*.parquet')")
        con.close()
    finally:
        os.chdir(here)
    os.makedirs(OUT, exist_ok=True)
    run([PY, "-c", "import duckdb,sys; duckdb.connect('panel.duckdb').execute(open(sys.argv[1], encoding='utf-8').read())",
         os.path.join(ROOT, "analysis", "build_hh.sql")], cwd=DATA)
    for script, args in [("causal.py", ["win"]), ("context_vs_demo.py", []), ("source_shows.py", [])]:
        say(f"Running analysis/{script}")
        run([PY, os.path.join(ROOT, "analysis", script)] + args, cwd=DATA)
    say("Building the app's fast tables (app/data/app.duckdb)")
    run([PY, os.path.join(ROOT, "app", "prep.py")], cwd=ROOT, env={"PANEL_DB": DB, "ANALYSIS_DIR": OUT})
    say("Making the messy test files (sample_messy/)")
    run([PY, os.path.join(ROOT, "sample_messy", "make_test_data.py")], cwd=ROOT)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rebuild", action="store_true", help="regenerate the data and rebuild everything")
    ap.add_argument("--no-launch", action="store_true", help="set up only, don't start the app")
    ap.add_argument("--homes", type=int, default=30000, help="households in the synthetic panel (default 30,000)")
    ap.add_argument("--port", default="8501")
    a = ap.parse_args()
    if sys.version_info < (3, 10):
        sys.exit("Python 3.10 or newer is needed.")
    if a.rebuild or not os.path.exists(APP_DB):
        build(a.homes)
    else:
        say("App data already built (use --rebuild to redo it)")
    if not a.no_launch:
        say(f"Starting Viewproof at http://localhost:{a.port}  (press Ctrl+C to stop)")
        subprocess.run([PY, "-m", "streamlit", "run", "main.py", "--server.port", a.port], cwd=os.path.join(ROOT, "app"))


if __name__ == "__main__":
    main()
