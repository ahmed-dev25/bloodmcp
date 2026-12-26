# bloodmcp container image (Linux x86_64).
#
# Build from the repository root after placing the Linux binaries in dist/linux-x64/:
#   docker build -f packaging/Dockerfile -t bloodmcp .
#
# Use as an MCP stdio server:
#   docker run -i --rm -v /host/work:/work bloodmcp filesystem --allow /work
FROM debian:trixie-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates tzdata git \
    && rm -rf /var/lib/apt/lists/*

COPY dist/linux-x64/bloodmcp /usr/local/bin/bloodmcp
COPY dist/linux-x64/bloodmcp-fetch /usr/local/bin/bloodmcp-fetch
COPY LICENSE NOTICE /usr/share/doc/bloodmcp/

RUN chmod +x /usr/local/bin/bloodmcp /usr/local/bin/bloodmcp-fetch

ENTRYPOINT ["bloodmcp"]
