import argparse
from dateutil.parser import parse as parse_dt
from send_email import authenticate_google, find_manager_approval, notify_employee_of_approval


def main():
    parser = argparse.ArgumentParser(description="Check manager approval for a leave subject and notify employee")
    parser.add_argument("--subject", required=True, help='Exact subject used in the leave email')
    parser.add_argument("--manager-email", required=True)
    parser.add_argument("--employee-email", required=True)
    parser.add_argument("--newer-days", default=60, type=int)
    args = parser.parse_args()

    gmail, _ = authenticate_google()
    msg = find_manager_approval(
        gmail_service=gmail,
        subject=args.subject,
        manager_email=args.manager_email,
        newer_than_days=args.newer_days,
    )
    if msg:
        print("Approval detected. Notifying employee...")
        notify_employee_of_approval(gmail, employee_email=args.employee_email, subject_prefix=args.subject)
    else:
        print("No approval reply found yet.")


if __name__ == "__main__":
    main()
