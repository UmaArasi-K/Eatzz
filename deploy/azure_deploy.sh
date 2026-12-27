#!/usr/bin/env bash
# Deploys the published image to Azure Container Apps. Run in Azure Cloud Shell (https://shell.azure.com).
# Secrets are typed at the prompts and stored as Container Apps secrets, never in the repository.
set -euo pipefail

RESOURCE_GROUP="${RESOURCE_GROUP:-eatzz-rg}"
LOCATION="${LOCATION:-centralindia}"
APP_NAME="${APP_NAME:-eatzz}"
ENVIRONMENT_NAME="${ENVIRONMENT_NAME:-eatzz-env}"
IMAGE="${IMAGE:-ghcr.io/umaarasi-k/eatzz:latest}"

read -rp "Azure OpenAI endpoint: " azure_openai_endpoint
read -rsp "Azure OpenAI API key: " azure_openai_api_key; echo
read -rp "Model deployment name [gpt-4.1-mini]: " llm_model
read -rp "API version [2024-08-01-preview]: " api_version
jwt_secret="$(openssl rand -hex 32)"

az extension add --name containerapp --upgrade --only-show-errors
az provider register --namespace Microsoft.App --wait
az provider register --namespace Microsoft.OperationalInsights --wait
az group create --name "$RESOURCE_GROUP" --location "$LOCATION" --output none
az containerapp env create --name "$ENVIRONMENT_NAME" --resource-group "$RESOURCE_GROUP" \
  --location "$LOCATION" --output none

# One replica only: the default SQLite database lives inside the container and resets on restart.
az containerapp create --name "$APP_NAME" --resource-group "$RESOURCE_GROUP" \
  --environment "$ENVIRONMENT_NAME" --image "$IMAGE" \
  --ingress external --target-port 8000 --min-replicas 1 --max-replicas 1 \
  --secrets azure-openai-key="$azure_openai_api_key" jwt-secret="$jwt_secret" \
  --env-vars AZURE_OPENAI_ENDPOINT="$azure_openai_endpoint" \
    AZURE_OPENAI_API_KEY=secretref:azure-openai-key JWT_SECRET=secretref:jwt-secret \
    LLM_MODEL="${llm_model:-gpt-4.1-mini}" API_VERSION="${api_version:-2024-08-01-preview}" \
  --output none

app_host="$(az containerapp show --name "$APP_NAME" --resource-group "$RESOURCE_GROUP" \
  --query properties.configuration.ingress.fqdn --output tsv)"
echo "Live at https://$app_host  (MCP endpoint: https://$app_host/mcp)"
