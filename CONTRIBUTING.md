# Contributing

Thank you for helping make Davnai's skills better. Ideas, bug reports and code are all welcome.

## Ideas and bugs

Open an [issue](https://github.com/davnaiOS/davnai-skills/issues). For a bug, say what you asked your AI to do, what
happened, and paste the last lines the script printed (`python davnai.py --version` tells us which version you have).
Please leave out anything private: your videos, transcripts, Brand Kit links and file paths with your name in them.

## Code

Pull requests are welcome. How they're handled:

1. **This repository is a copy.** It's updated automatically from Davnai's own code each time Davnai releases, and each
   update replaces what's here. So a pull request isn't merged here directly (it would be lost at the next update).
2. **We review every line.** If we take your change, we copy it into Davnai's code, test it, and it comes back here in
   the next release, with you credited in the commit message and the release notes. Then we close your pull request
   with a link to it.
3. **We may say no, or change it.** The skill runs on people's own computers, so we're strict about what it does.

Changes that are most likely to be taken:

- Small and focused: one fix or one feature per pull request, with a test in `tests/` when it changes the script.
- Plain, readable code. No minified, encoded or generated code, and no large binary files.
- No new downloads, network calls, installers, telemetry or third-party packages without talking to us first in an issue.
- Run the tests before sending: `python -m pytest tests` (needs ffmpeg).

By sending a pull request you agree that your contribution is licensed under this repository's [MIT licence](LICENSE).

## Security

Found a security problem? Please don't open a public issue: [contact Davnai](https://davnai.com/contact) and we'll reply
quickly.
