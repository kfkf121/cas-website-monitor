# Website Change Monitor (Cloud Version)

Monitors websites for changes every hour using GitHub Actions. Runs 24/7 for free, even when your computer is off.

## Quick Setup

### 1. Create a GitHub Repository

```bash
cd website-monitor-cloud
git init
git add .
git commit -m "Initial commit"
```

Then create a new repository on GitHub and push:
```bash
git remote add origin https://github.com/YOUR_USERNAME/website-monitor.git
git branch -M main
git push -u origin main
```

### 2. Configure Websites to Monitor

Edit `config.json` and add your websites:

```json
{
  "websites": [
    "https://example.com",
    "https://news.ycombinator.com",
    "https://your-favorite-site.com/page"
  ],
  "email": {
    "enabled": false
  }
}
```

Commit and push the changes.

### 3. Enable the Workflow

1. Go to your GitHub repository
2. Click **Actions** tab
3. Click **"I understand my workflows, go ahead and enable them"**
4. The monitor will now run every hour automatically

### 4. (Optional) Set Up Email Notifications

To receive email alerts when a website changes:

1. Go to your repo → **Settings** → **Secrets and variables** → **Actions**
2. Add these secrets:

| Secret Name | Value |
|-------------|-------|
| `EMAIL_ENABLED` | `true` |
| `SMTP_SERVER` | `smtp.gmail.com` |
| `SMTP_PORT` | `587` |
| `SENDER_EMAIL` | Your Gmail address |
| `SENDER_PASSWORD` | Your Gmail App Password* |
| `RECIPIENT_EMAIL` | Where to send alerts |

*For Gmail, you need an [App Password](https://support.google.com/accounts/answer/185833), not your regular password.

## How It Works

1. GitHub Actions runs the monitor script every hour
2. The script fetches each website and computes a hash of the content
3. If the hash differs from the previous check, a change is detected
4. Snapshots are stored in the `snapshots/` folder and cached between runs
5. Results are saved as artifacts you can download

## Manual Check

To run a check immediately:

1. Go to **Actions** → **Website Monitor**
2. Click **Run workflow** → **Run workflow**

## View Results

- Go to **Actions** tab
- Click on any workflow run
- Download the `monitor-results` artifact

## Local Testing

Run locally to test:
```bash
python monitor.py
```

## Customizing Check Frequency

Edit `.github/workflows/monitor.yml` and change the cron schedule:

```yaml
schedule:
  - cron: '0 * * * *'    # Every hour (current)
  - cron: '*/30 * * * *' # Every 30 minutes
  - cron: '0 */6 * * *'  # Every 6 hours
  - cron: '0 0 * * *'    # Once daily at midnight
```

## Limitations

- GitHub Actions has usage limits for free accounts (2000 minutes/month)
- Running hourly uses ~720 minutes/month, well within limits
- Websites with dynamic content (timestamps, ads) may trigger false positives
