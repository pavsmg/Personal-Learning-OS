# Keeps a read-only clone of the vault fresh (decisions.md #88). The only
# container that holds the GitHub deploy key; the MCP server never sees it.
FROM alpine:3.22
RUN apk add --no-cache git openssh-client \
 && adduser -D -H -u 10001 -s /sbin/nologin vaultsync \
 && mkdir /vault && chown vaultsync:vaultsync /vault
COPY github_known_hosts /etc/ssh/ssh_known_hosts
COPY sync.sh /usr/local/bin/vault-sync
USER vaultsync
ENV HOME=/tmp
CMD ["vault-sync"]
