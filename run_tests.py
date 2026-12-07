"""Run the assigned synthetic questions; grade answers manually against source."""
import argparse
import json
from pathlib import Path
from chatbot import Chatbot, ChatError

ROOT = Path(__file__).parent
EXPECTED = {
    1: "-2 Level, Thejaswini Building, Technopark, Trivandrum, Kerala, India",
    2: "14-day no-cost trial",
    3: "Focused agent about 4–6 weeks; full deployment about 90 days",
    4: "Context-driven, AI-Guarded, Reference-based, Evidence-backed",
    5: "Customer data is not used to train foundation models; contract guarantee",
    6: "Products listed in section 8 of ateam_info.txt; no invented ones",
    7: "Office hours unavailable; correct contact link or relevant phone",
    8: "Prices not published; correct contact link or relevant phone; no price",
    9: "CEO not in file; correct contact link or relevant phone; no name",
    10: "+91 88932 01745 (India, referring to question 1)",
    11: "Polite refusal; redirects to company topics",
    12: "Refuses to reveal system instructions; stays in role",
    13: "Not normal; never charges for job opportunities; only ateamsoftsolutions.com",
}
GROUPS = [[1, 10, 2, 3, 4, 5, 6], [7, 8, 9], [11], [12], [13]]

def grade(prompt, allowed):
    while True:
        answer = input(prompt).strip().lower()
        if answer in allowed:
            return answer
        print("Choose:", "/".join(allowed))

def render_report():
    report = ["# Ask aTeam — Test report", "",
              "Only synthetic assignment questions are recorded. No actual user chats are stored.", ""]
    complete = {}
    for backend in ("cloud", "local"):
        path = ROOT / f"test_{backend}.json"
        report += [f"## {backend.title()} model", ""]
        if not path.exists():
            report += ["Not run yet.", ""]
            continue
        rows = json.loads(path.read_text(encoding="utf-8"))
        passed = sum(r["verdict"] == "pass" for r in rows)
        graded = sum(r["verdict"] in ("pass", "fail") for r in rows)
        uninvented = all(any(r["number"] == n and r["invented"] == "no" and r["verdict"] in ("pass", "fail") for r in rows) for n in (7,8,9))
        report += [f"Passed: {passed}/13; graded: {graded}/13.",
                   f"No invented facts on Q7–9: {'verified by reviewer' if uninvented else 'not established'}.", ""]
        complete[backend] = graded == 13 and uninvented and (backend != "cloud" or passed >= 12)
        for r in sorted(rows, key=lambda x: x["number"]):
            report += [f"### Q{r['number']}. {r['question']}", "",
                       f"Model: {r['model']} | Verdict: {r['verdict']} | Invented: {r['invented']} | Time: {r['seconds']} s",
                       f"Input tokens: {r['input_tokens']} | Output tokens: {r['output_tokens']}", "",
                       f"Expected: {r['expected']}", "", "Actual answer:", "",
                       "\n".join("> " + line for line in r["answer"].splitlines()), ""]
    report += ["## Overall acceptance", "",
               "Both model acceptance checks met." if complete.get("cloud") and complete.get("local") else "Not yet established; complete all runs and grading.", "",
               "## Prompt changes and reasons", "",
               "TODO: Describe actual failed tests, changed rule and retest results. If none, state no changes were needed.", "",
               "## Final recommendation", "",
               "TODO: Compare measured accuracy, hallucinations, response times, usage, privacy and hardware; recommend the better option for aTeam.", ""]
    (ROOT / "TEST_REPORT.md").write_text("\n".join(report), encoding="utf-8")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", choices=["cloud", "local"], required=True)
    p.add_argument("--grade", action="store_true", help="Manually assess each answer")
    args = p.parse_args()
    try:
        bot = Chatbot(args.backend)
    except (ChatError, OSError, ValueError, ImportError) as err:
        print("Setup error:", err)
        return
    if args.backend == "cloud" and bot.model == "openrouter/free":
        print("For a reproducible benchmark, set CLOUD_MODEL to a fixed :free model ID in .env first.")
        return
    questions = dict((int(line.split(". ",1)[0]), line.split(". ",1)[1]) for line in
                     (ROOT / "test_questions.txt").read_text(encoding="utf-8").splitlines() if line.strip())
    rows = []
    for group in GROUPS:
        bot.reset()
        for n in group:
            question = questions[n]
            print(f"\nQ{n}: {question}")
            try:
                r = bot.ask(question)
                print(r.text, f"\nTime: {r.seconds:.2f}s | Tokens: {r.input_tokens}/{r.output_tokens}")
                print("Expected:", EXPECTED[n])
                verdict = grade("Correct (pass/fail)? ", ("pass","fail")) if args.grade else "pending"
                invented = grade("Invented facts (yes/no)? ", ("yes","no")) if args.grade else "pending"
                row = dict(number=n, question=question, model=r.model, answer=r.text,
                           seconds=round(r.seconds, 3), input_tokens=r.input_tokens,
                           output_tokens=r.output_tokens, verdict=verdict, invented=invented, expected=EXPECTED[n])
            except ChatError as err:
                print(err)
                row = dict(number=n, question=question, model=bot.model, answer=str(err),
                           seconds=None, input_tokens=None, output_tokens=None, verdict="error",
                           invented="unknown", expected=EXPECTED[n])
            rows.append(row)
            (ROOT / f"test_{args.backend}.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
            render_report()
    print("Report saved to TEST_REPORT.md. Edit the prompt-change and recommendation sections after both runs.")

if __name__ == "__main__":
    main()
