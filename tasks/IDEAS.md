# Ideas

Ideas with a task number are scheduled. To schedule another, write a task file and add it to [TODO.md](TODO.md).

## Games

| Game | What the player does | Teaches | Size | Task |
|---|---|---|---|---|
| **Caesar Cracker** | Breaks a ciphertext with a letter-frequency chart | Why simple ciphers fail | S | 9 |
| **Break the Key** | Plays Eve: factors a public key to read a message | Why key size matters | S | 10 |
| **Phish or Legit?** | Judges emails and links, then sees the clues | Spotting phishing | M | 11 |
| **SQL Injection Escape Room** | Breaks into a simulated login, then picks the fix | Attack and defense | M | 12 |
| Beat the Cracker | Builds the strongest password under a length limit | Length beats symbols | S | |
| Firewall Defender | Orders allow/deny rules, then traffic arrives | Rule order, default deny | M | |
| Handshake Shuffle | Puts the TLS messages in the right order | TLS flow | S | |
| Token Forger | Finds which server accepts a tampered JWT | `alg: none`, weak secrets, missing expiry | M | |
| Log Detective | Finds the attack hidden in server logs | Incident response | M | |
| Breach Day | Makes timed choices during an incident | Contain, investigate, notify | L | |

## Concepts

| Concept | Interactive idea | Size | Task |
|---|---|---|---|
| **Key stretching** | Iterations slider: your cost compared with the attacker's | S | 1, 6 |
| **Two-factor codes (TOTP)** | Live codes with each step shown | S | 7 |
| **CSRF** | Switch SameSite and tokens on and off | S | 8 |
| Block cipher modes | Encrypt a picture: ECB leaves the outline visible, CBC hides it | M | |
| Certificate chains | Break one link and see the browser's error | M | |
| Man in the middle | Mallory intercepts Diffie-Hellman; signatures stop it | M | |
| Broken access control (IDOR) | Change an ID in a URL and read someone else's invoice | S | |
| Content Security Policy | Build a policy and see what it blocks | M | |
| Passkeys | Why a fake site can't reuse the login | M | |
| Merkle trees | Change one leaf and watch the root change | S | |

## Quiz

- **Final quiz** (task 13): 10 mixed questions, explanations, a score per topic, and "Practice weak topics".
- **Leaderboard** (task 16): best score, with faster time as the tie-breaker.
- Later: a daily question, a printable certificate, a three-question mini quiz per concept, and questions with changing numbers.

## Platform

- Guided paths, such as "Web security in 30 minutes"
- Classroom mode: a join code and a shared leaderboard
- Badges, such as "Cracked every cipher"
- Links that restore a page's inputs
- Translations

## Fixes noticed

- **SQL injection simulator, `OR` before a comment** (seen in task 12): in `sqli_sim.py`, a `--` comment makes `/api/sqli` return only the user named in the username, even when the password injects an `OR` first (password `x' OR 2>1 --` returns just `admin`; a real database would return every row). Changing it changes `/api/sqli`, so it was left alone; the Escape Room never awards a win for an `OR` it can't evaluate.
