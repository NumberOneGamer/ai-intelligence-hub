# 03 - User Onboarding

Status: Phase 4 | Code: `screens.start`, `screens.home`, `users.py`

## Flow

1. User sends /start. The bot creates a `bot_user` row (first contact only) and records `bot_started` once.
2. Reply: product name and tagline, one paragraph on how it works, free versus premium, three buttons.
3. First tap on Start exploring (Home) marks the user onboarded and records `onboarding_completed` once.
4. The user can search, browse or open any menu immediately. No questionnaire. Preferences are optional and live under Account.

## What is stored at onboarding

Telegram user id, first and last interaction time, status, onboarded flag. Nothing else. No name, username, phone, language, or message text. See [07](07-user-data-and-privacy.md).

## What is never asked

Passwords, login codes, card numbers, personal details. The support text tells users not to send them to anyone, including the bot.

## Wording

English, short, no hype. The welcome states the free and premium difference plainly and says premium access is not available through the bot yet.

## Tests

`test_handlers.Commands.test_start_onboarding_creates_user_and_event`: user row created once, `bot_started` once, `onboarding_completed` once even with repeated /start and Home taps.
