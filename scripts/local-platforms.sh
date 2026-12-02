#!/usr/bin/env bash
# 管理本机 Grape / LoopForge 两个 DevOps 平台容器。
# 路径可用环境变量覆盖，便于换机器后不改脚本。
set -euo pipefail

GRAPE_DEPLOY_DIR="${GRAPE_DEPLOY_DIR:-C:/Users/19456/WorkBuddy/2026-10-21-22-06-08/grape/deploy}"
LOOPFORGE_DIR="${LOOPFORGE_DIR:-C:/Users/19456/WorkBuddy/2026-10-21-22-06-08/LoopForge}"

grape() {
  docker compose --env-file "${GRAPE_DEPLOY_DIR}/../.env" -f "${GRAPE_DEPLOY_DIR}/docker-compose.yml" -p grape "$@"
}

loopforge() {
  docker compose --profile platform -f "${LOOPFORGE_DIR}/compose.yaml" -p loopforge "$@"
}

usage() {
  echo "用法: $0 {start|stop|status|health}"
  echo "  start   启动两个平台并等待健康"
  echo "  stop    停止两个平台（保留数据卷）"
  echo "  status  显示容器状态"
  echo "  health  探测两个 HTTP 入口"
}

case "${1:-}" in
  start)
    grape up -d --wait
    loopforge up -d --wait
    ;;
  stop)
    loopforge down
    grape down
    ;;
  status)
    echo "=== Grape ==="
    grape ps
    echo "=== LoopForge ==="
    loopforge ps
    ;;
  health)
    echo -n "Grape    http://127.0.0.1/api/health -> "
    curl -s -o /dev/null -w '%{http_code}\n' --max-time 5 http://127.0.0.1/api/health
    echo -n "LoopForge http://127.0.0.1:8090/api/health -> "
    curl -s -o /dev/null -w '%{http_code}\n' --max-time 5 http://127.0.0.1:8090/api/health
    ;;
  *)
    usage
    exit 1
    ;;
esac
