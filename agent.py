import csv
import random
import argparse
from datetime import datetime
from dateutil.parser import parse as parse_dt

from send_email import (
    authenticate_google,
    create_message,
    send_message,
    create_busy_event,
    TZ,
)
from generate_leave_email import generate_leave_email



def _load_employee(csv_path: str, user_id: str):
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["user_id"] == str(user_id):
                return row
    raise ValueError(f"user_id {user_id} not found in {csv_path}")


def main():
    parser = argparse.ArgumentParser(description="Leave Agent")
    parser.add_argument("--csv", default="employees.csv", help="Path to employee CSV")
    parser.add_argument("--user-id", required=True, help="Employee user_id from CSV")
    parser.add_argument("--start", required=True, help="Leave start date (YYYY-MM-DD)")
    parser.add_argument("--end", required=True, help="Leave end date (YYYY-MM-DD)")
    parser.add_argument("--reason", required=True, help="Reason for leave")
    parser.add_argument("--manager-name", default=None, help="Optional manager name")
    parser.add_argument("--dry-run", action="store_true", help="Print only, do not send/create")
    args = parser.parse_args()

    emp = _load_employee(args.csv, args.user_id)
    employee_name = emp["name"]
    employee_email = emp["email"]
    manager_email = emp["manager_email"]

    start = parse_dt(args.start).date()
    end = parse_dt(args.end).date()

    subject = f"Leave Request: {employee_name} | {start.strftime('%d %b %Y')} – {end.strftime('%d %b %Y')}"
    email_body = generate_leave_email(employee_name, start, end, args.reason, args.manager_name)

    print("=== Preview ===")
    print("To:", manager_email)
    print("Subject:", subject)
    print("Body:\n", email_body)
    print("================")

    if args.dry_run:
        return


    if args.dry_run:
        return

    gmail, cal = authenticate_google()

    # Send email to manager
    msg = create_message(
        sender=employee_email,  # Gmail will still send as the auth'd user
        to=manager_email,
        subject=subject,
        message_text=email_body
    )
    send_message(gmail, msg)

    # Create Calendar OOO/Busy event, add manager as attendee so they see the block
    create_busy_event(
    cal_service=cal,
    calendar_id="primary",
    summary=employee_name,
    start_date=start,
    end_date=end,
    description=f"Reason: {args.reason}",
)


    print("Done: email sent and calendar blocked.")


if __name__ == "__main__":
    main()
