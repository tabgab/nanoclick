# Nano Clicker Bot

An automated bot for clicking on [thenanobutton.com](https://thenanobutton.com/) to earn Nano cryptocurrency.

## Features
- **Automated Clicking**: Uses a "Pulse Hold" strategy to mimic human behavior.
- **Captcha Handling**: Detects Cloudflare Turnstile captchas and attempts to solve them automatically using advanced interactions (Locator clicks, Neutral clicks).
- **Stealth Mode**: Uses a persistent browser profile and stealth arguments to evade detection.
- **Assisted Mode**: Pauses and alerts the user if manual verification is required.
- **Withdrawal**: Automatically withdraws earnings when the session limit is reached.

## Setup
1.  Clone the repository.
2.  Create a virtual environment: `python3 -m venv venv`
3.  Activate it: `source venv/bin/activate`
4.  Install dependencies: `pip install -r requirements.txt`
5.  Run: `python main.py --wallet <YOUR_WALLET_ADDRESS>`

## Configuration
Pass your wallet address as a command-line argument:
`python main.py --wallet your_wallet_address`
