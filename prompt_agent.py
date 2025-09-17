import json
import re
from dateutil.parser import parse as parse_date
from agent import main as agent_main

# Try to load model for planning + parsing
try:
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    model_name = "google/flan-t5-small"
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
    USE_LLM = True
except Exception:
    USE_LLM = False


def interpret_prompt(prompt: str):
    """Extract structured info from natural prompt."""
    if USE_LLM:
        instruction = (
            "Extract this leave request into JSON with keys: "
            "user_id, start, end, reason. "
            "Dates must be in YYYY-MM-DD format.\n"
            f"Prompt: {prompt}"
        )
        inputs = tokenizer(instruction, return_tensors="pt")
        outputs = model.generate(**inputs, max_length=200)
        decoded = tokenizer.decode(outputs[0], skip_special_tokens=True).strip()

        try:
            data = json.loads(decoded)
            if all(k in data for k in ["user_id", "start", "end", "reason"]):
                return data
        except Exception:
            print("⚠️ AI JSON parse failed, falling back to regex/dateutil…")

    # ---- Regex/dateutil fallback ----
    emp_match = re.search(r"(?:employee\s*id\s*is\s*)(\d+)", prompt, re.IGNORECASE)
    user_id = emp_match.group(1) if emp_match else "1"

    dates = re.findall(r"(\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{4})", prompt)
    start, end = None, None
    if len(dates) >= 1:
        start = parse_date(dates[0], dayfirst=True).strftime("%Y-%m-%d")
    if len(dates) >= 2:
        end = parse_date(dates[1], dayfirst=True).strftime("%Y-%m-%d")

    reason = "personal reasons"
    reason_match = re.search(r"(?:because|due to|for)\s+([a-zA-Z\s]+)", prompt, re.IGNORECASE)
    if reason_match:
        reason = reason_match.group(1).strip()
        reason = reason.replace("I have a", "").replace("I have", "").strip()

    return {"user_id": user_id, "start": start, "end": end, "reason": reason}


def plan_from_prompt(prompt: str):
    """Generate a plan of steps from the natural prompt."""
    if not USE_LLM:
        # Simple hardcoded plan for leave requests
        return [
            "Generate leave email draft",
            "Send email to manager",
            "Block calendar as OOO"
        ]

    instruction = (
        f"You are an AI planner. The user said: '{prompt}'.\n"
        "List the steps you should perform as a plan, one per line.\n"
        "Focus on concrete actions like 'Generate leave email draft', 'Send email', 'Block calendar'."
    )
    inputs = tokenizer(instruction, return_tensors="pt")
    outputs = model.generate(**inputs, max_length=200)
    decoded = tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
    return decoded.split("\n")


def main():
    prompt = input("Enter your prompt: ").strip()
    data = interpret_prompt(prompt)

    print("\n✅ Parsed:")
    print(json.dumps(data, indent=2))

    # Show plan
    plan = plan_from_prompt(prompt)
    print("\n📝 Proposed Plan:")
    for step in plan:
        print("-", step)

    choice = input("\nDo you want me to execute this plan? (y/n): ").strip().lower()
    if choice != "y":
        print("❌ Cancelled by user.")
        return

    # Execute plan → call agent.py
    import sys
    sys.argv = [
        "agent.py",
        "--user-id", data["user_id"],
        "--start", data["start"],
        "--end", data["end"],
        "--reason", data["reason"]
    ]
    agent_main()


if __name__ == "__main__":
    main()
