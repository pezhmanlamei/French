# The teacher online: Claude on your phone (and claude.ai)

A connector installed on your computer is only seen by Claude Desktop on that computer. To use the
teacher in the **Claude phone app** (text or voice mode) and on claude.ai, run it online once and add
it to your Claude account as a **custom connector**. It is then available on every device where you
use that account.

`french-teacher-fa --remote` serves the teacher at `https://<your host>/mcp` with a sign-in: when you
add the connector, Claude opens a small page that asks for **your password**. Nobody without it can
read or change your progress. One deployment is for one learner; anyone else deploys their own copy.

Below is a free setup on **Hugging Face Spaces**, with no credit card. Your progress is copied every
minute to a **private** Hugging Face dataset, because a free Space loses its disk when it restarts.

## 1. Hugging Face account and token

1. Create a free account at <https://huggingface.co/join>.
2. Go to **Settings → Access Tokens → Create new token**, type **Write**, name it `french-teacher`.
   Copy it (you will paste it in step 2.4, in Hugging Face, nowhere else).

## 2. Create the Space

1. <https://huggingface.co/new-space>: name `french-teacher`, SDK **Docker** → **Blank**, hardware
   **CPU basic (free)**, visibility **Public** (the code is public anyway; your data and secrets stay
   private, and Claude must be able to reach the address).
2. In the Space, **Files → Add file → Create a new file**: create `Dockerfile` with the content of
   [deploy/huggingface-space/Dockerfile](../deploy/huggingface-space/Dockerfile), then replace
   `README.md` with [deploy/huggingface-space/README.md](../deploy/huggingface-space/README.md).
3. **Settings → Variables and secrets → New secret**:
   - `FRENCH_TEACHER_PASSWORD`: a password you choose (at least 8 characters).
   - `HF_TOKEN`: the token from step 1.
4. Wait until the Space shows **Running** (a few minutes the first time). Its address is
   `https://<your-username>-french-teacher.hf.space`; opening it shows a short page with the
   connector URL. `…/health` shows the version and the time of the last backup.

The Space finds its own address and keeps your data in the private dataset
`<your-username>/french-teacher-data` (created automatically). To use another name, add the
variables `FRENCH_TEACHER_PUBLIC_URL` or `FRENCH_TEACHER_BACKUP_REPO`.

## 3. Add it to Claude

1. On claude.ai (computer browser): **Settings → Connectors → Add custom connector**.
2. Name: `معلم فرانسه`; URL: `https://<your-username>-french-teacher.hf.space/mcp` → **Add**.
3. Click **Connect**: a page «معلم فرانسه — ورود» opens. Enter your password → you are sent back to
   Claude, connected.
4. On your phone, open the Claude app (same account). In a new chat, make sure the connector is
   on (the tools / ➕ menu) and write «کلاس امروز را شروع کن», or start voice mode and say it.

## Notes

- **Sleep**: a free Space sleeps after about two days without use; the first message afterwards
  can take a minute while it wakes up. Your data comes back from the private dataset.
- **Voice**: on the phone, Claude's own voice mode is the voice. `speak`, `listen` and the Telegram
  export tools exist only in the local (computer) install, so the online teacher leaves them out
  and asks you to say things aloud instead.
- **Update**: Space **Settings → Factory rebuild** installs the newest version from GitHub.
- **Change the password**: edit the secret and restart the Space; then reconnect in Claude.
- **Security**: sign-in tokens are stored only as hashes; the sign-in page accepts redirects only
  to Claude (claude.ai / claude.com, and localhost for Claude Code) and locks after 10 wrong
  passwords for 15 minutes.

## Other hosts

Any host that runs a Docker image or Python works: run `french-teacher-fa --remote` with
`FRENCH_TEACHER_PASSWORD`, `FRENCH_TEACHER_PUBLIC_URL` (its public https address) and `PORT`.
On a host with a persistent disk, point `FRENCH_TEACHER_DATA_DIR` at it and skip `HF_TOKEN`.
