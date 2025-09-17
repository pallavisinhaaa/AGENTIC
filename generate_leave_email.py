from typing import Optional
from datetime import date
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer


model_name = "google/flan-t5-base"  
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForSeq2SeqLM.from_pretrained(model_name)


def generate_leave_email(
    employee_name: str,
    start: date,
    end: date,
    reason: str,
    manager_name: Optional[str] = None,
) -> str:
    """
    Generate one formal leave email using AI only.
    """
    prompt = (
    "Write a professional formal leave request email.\n\n"
    "Include:\n"
    f"- Greeting to {manager_name or 'Manager'}\n"
    f"- State that {employee_name} requests leave from {start.strftime('%A, %d %B %Y')} "
    f"to {end.strftime('%A, %d %B %Y')} due to {reason}\n"
    "- Mention that tasks have been handed over and urgent matters can be handled\n"
    "- Close with Regards and the employee's name\n\n"
    "Output only the email text, nothing else."
)

    inputs = tokenizer(prompt, return_tensors="pt")
    outputs = model.generate(**inputs, max_length=300)
    decoded = tokenizer.decode(outputs[0], skip_special_tokens=True)

    return decoded.strip()
