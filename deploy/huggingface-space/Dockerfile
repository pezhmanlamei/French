# The French teacher online, on a free Hugging Face Space (Docker).
# Copy this file and README.md into a new Docker Space; set the secrets described in docs/remote.md.
FROM python:3.12-slim

RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    FRENCH_TEACHER_DATA_DIR=/home/user/data \
    PORT=7860

# The latest version from GitHub. To update the teacher: Space settings → "Factory rebuild".
RUN pip install --no-cache-dir --user \
    "french-teacher-fa[remote] @ https://github.com/pezhmanlamei/French/archive/refs/heads/main.zip"

EXPOSE 7860
CMD ["french-teacher-fa", "--remote"]
