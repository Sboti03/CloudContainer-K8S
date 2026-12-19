#!/usr/bin/env bash
set -euo pipefail

if ! command -v helm >/dev/null 2>&1; then
    echo "Error: helm is not installed (https://helm.sh/docs/intro/install/)" >&2
    exit 1
fi

RELEASE=webapp
NAMESPACE=w1lsi7
CHART="$(dirname "$0")/helm/webapp"

if helm status "$RELEASE" --namespace "$NAMESPACE" >/dev/null 2>&1; then
    echo "Release '$RELEASE' exists, upgrading..."
    helm upgrade "$RELEASE" "$CHART" --namespace "$NAMESPACE" "$@"
else
    echo "Release '$RELEASE' not found, installing..."
    helm install "$RELEASE" "$CHART" --namespace "$NAMESPACE" --create-namespace "$@"
fi

helm status "$RELEASE" --namespace "$NAMESPACE"
