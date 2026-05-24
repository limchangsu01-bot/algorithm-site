FROM gcc:13

# coreutils 'timeout' is already in glibc-based image
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 \
    && rm -rf /var/lib/apt/lists/*

COPY judge.sh runner.py /judge/
RUN chmod +x /judge/judge.sh

WORKDIR /work
ENTRYPOINT ["/judge/judge.sh"]
