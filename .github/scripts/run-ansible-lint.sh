#!/usr/bin/env bash
# Symlink this collection into ANSIBLE_COLLECTIONS_PATH so offline ansible-lint
# syntax-check can resolve FQCNs like zjleblanc.reporting.cve_info.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
COLL_NS="${ROOT}/.ansible/collections/ansible_collections/zjleblanc"
COLL_PATH="${COLL_NS}/reporting"

mkdir -p "${COLL_NS}"
ln -sfn "${ROOT}" "${COLL_PATH}"

export ANSIBLE_COLLECTIONS_PATH="${ROOT}/.ansible/collections${ANSIBLE_COLLECTIONS_PATH:+:${ANSIBLE_COLLECTIONS_PATH}}"

cd "${ROOT}"
exec ansible-lint "$@"
