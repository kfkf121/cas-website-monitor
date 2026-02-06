#!/usr/bin/env python3
"""
Website Change Monitor - Cloud Version
Runs on GitHub Actions, checks websites hourly, sends email notifications.
"""

import hashlib
import json
import os
import smtplib
import sys
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
import difflib


# Load configuration from environment or config file
def get_config():
    """Get configuration from environment variables or config file."""
    config_file = os.path.join(os.path.dirname(__file__), "config.json")

    if os.path.exists(config_file):
        with open(config_file, 'r') as f:
            return json.load(f)

    # Fall back to environment variables
    websites = os.environ.get("MONITOR_WEBSITES", "").split(",")
    websites = [w.strip() for w in websites if w.strip()]

    return {
        "websites": websites,
        "email": {
            "enabled": os.environ.get("EMAIL_ENABLED", "false").lower() == "true",
            "smtp_server": os.environ.get("SMTP_SERVER", "smtp.gmail.com"),
            "smtp_port": int(os.environ.get("SMTP_PORT", "587")),
            "sender_email": os.environ.get("SENDER_EMAIL", ""),
            "sender_password": os.environ.get("SENDER_PASSWORD", ""),
            "recipient_email": os.environ.get("RECIPIENT_EMAIL", "")
        }
    }


def fetch_website(url):
    """Fetch website content."""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
    }
    request = Request(url, headers=headers)

    try:
        with urlopen(request, timeout=30) as response:
            content = response.read().decode('utf-8', errors='ignore')
            return content, None
    except HTTPError as e:
        return None, f"HTTP Error {e.code}: {e.reason}"
    except URLError as e:
        return None, f"URL Error: {e.reason}"
    except Exception as e:
        return None, f"Error: {str(e)}"


def get_content_hash(content):
    """Get hash of content for comparison."""
    return hashlib.sha256(content.encode()).hexdigest()


def get_snapshot_path(url):
    """Get the path for storing snapshots."""
    url_hash = hashlib.md5(url.encode()).hexdigest()
    snapshots_dir = os.path.join(os.path.dirname(__file__), "snapshots")
    os.makedirs(snapshots_dir, exist_ok=True)
    return os.path.join(snapshots_dir, f"{url_hash}.json")


def load_snapshot(url):
    """Load previous snapshot for a URL."""
    path = get_snapshot_path(url)
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None


def save_snapshot(url, content, content_hash):
    """Save current snapshot."""
    path = get_snapshot_path(url)
    data = {
        "url": url,
        "content": content,
        "hash": content_hash,
        "timestamp": datetime.now().isoformat()
    }
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)


def get_diff(old_content, new_content):
    """Generate a diff between old and new content."""
    old_lines = old_content.splitlines()
    new_lines = new_content.splitlines()

    diff = list(difflib.unified_diff(
        old_lines, new_lines,
        fromfile='Previous',
        tofile='Current',
        lineterm=''
    ))

    return '\n'.join(diff[:100])  # Limit diff size


def send_email_notification(config, url, diff_text):
    """Send email notification about website change."""
    email_config = config.get("email", {})

    if not email_config.get("enabled"):
        print("  Email notifications disabled")
        return False

    try:
        msg = MIMEMultipart()
        msg['From'] = email_config['sender_email']
        msg['To'] = email_config['recipient_email']
        msg['Subject'] = f"Website Changed: {url}"

        body = f"""
Website Change Detected!

URL: {url}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Changes:
{'-' * 50}
{diff_text}
{'-' * 50}

This is an automated message from Website Monitor.
        """

        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP(email_config['smtp_server'], email_config['smtp_port'])
        server.starttls()
        server.login(email_config['sender_email'], email_config['sender_password'])
        server.send_message(msg)
        server.quit()

        print("  Email notification sent!")
        return True

    except Exception as e:
        print(f"  Failed to send email: {e}")
        return False


def check_website(url, config):
    """Check a single website for changes."""
    print(f"\nChecking: {url}")

    # Fetch current content
    content, error = fetch_website(url)

    if error:
        print(f"  Error: {error}")
        return {"url": url, "status": "error", "error": error}

    current_hash = get_content_hash(content)

    # Load previous snapshot
    snapshot = load_snapshot(url)

    if snapshot is None:
        # First time - save initial snapshot
        save_snapshot(url, content, current_hash)
        print("  Initial snapshot saved")
        return {"url": url, "status": "initial"}

    # Compare
    if snapshot['hash'] != current_hash:
        print("  CHANGE DETECTED!")
        diff_text = get_diff(snapshot['content'], content)

        # Send notification
        send_email_notification(config, url, diff_text)

        # Save new snapshot
        save_snapshot(url, content, current_hash)

        return {
            "url": url,
            "status": "changed",
            "previous_check": snapshot['timestamp'],
            "diff": diff_text
        }
    else:
        print("  No changes")
        # Update timestamp
        save_snapshot(url, content, current_hash)
        return {"url": url, "status": "unchanged"}


def main():
    """Main function."""
    print("=" * 60)
    print("Website Change Monitor")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    config = get_config()
    websites = config.get("websites", [])

    if not websites:
        print("\nNo websites configured!")
        print("Add websites to config.json or set MONITOR_WEBSITES environment variable")
        sys.exit(1)

    print(f"\nMonitoring {len(websites)} website(s)")

    results = []
    changes_detected = []

    for url in websites:
        result = check_website(url, config)
        results.append(result)
        if result['status'] == 'changed':
            changes_detected.append(url)

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total websites: {len(websites)}")
    print(f"Changes detected: {len(changes_detected)}")

    if changes_detected:
        print("\nChanged websites:")
        for url in changes_detected:
            print(f"  - {url}")

    # Save results for GitHub Actions
    results_file = os.path.join(os.path.dirname(__file__), "results.json")
    with open(results_file, 'w') as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "results": results,
            "changes_count": len(changes_detected)
        }, f, indent=2)

    print(f"\nResults saved to: {results_file}")

    # Exit with code 1 if changes detected (useful for CI)
    if changes_detected:
        sys.exit(0)  # Still success, but changes detected

    sys.exit(0)


if __name__ == "__main__":
    main()
