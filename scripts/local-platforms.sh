#!/usr/bin/env bash
# 管理本机 Grape / LoopForge 两个 DevOps 平台容器。
# 路径可用环境变量覆盖，便于换机器后不改脚本。
set -euo pipefail

# 本机绝对路径不入库。使用 start/stop/status 前须设置下面两个环境变量，
# 例如：export GRAPE_DEPLOY_DIR=/path/to/grape/deploy LOOPFORGE_DIR=/path/to/LoopForge
GRAPE_DEPLOY_DIR="${GRAPE_DEPLOY_DIR:-}"
LOOPFORGE_DIR="${LOOPFORGE_DIR:-}"

require_dirs() {
  if [ -z "$GRAPE_DEPLOY_DIR" ] || [ -z "$LOOPFORGE_DIR" ]; then
    echo "请先设置 GRAPE_DEPLOY_DIR 与 LOOPFORGE_DIR 两个环境变量（本机路径不写入仓库）" >&2
    return 1
  fi
}

grape() {
  docker compose --env-file "${GRAPE_DEPLOY_DIR}/../.env" -f "${GRAPE_DEPLOY_DIR}/docker-compose.yml" -p grape "$@"
}

loopforge() {
  docker compose --profile platform -f "${LOOPFORGE_DIR}/compose.yaml" -p loopforge "$@"
}

usage() {
  echo "用法: $0 {start|stop|status|health|cli}"
  echo "  start   启动两个平台并等待健康"
  echo "  stop    停止两个平台（保留数据卷）"
  echo "  status  显示容器状态"
  echo "  health  探测两个 HTTP 入口"
  echo "  cli <引擎>  列出 LoopForge 引擎状态；engine=pi|opencode|dsh 等"
}

case "${1:-}" in
  start)
    require_dirs
    grape up -d --wait
    loopforge up -d --wait
    ;;
  stop)
    require_dirs
    loopforge down
    grape down
    ;;
  status)
    require_dirs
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
  cli)
    # 需要浏览器登录后写入 cookie 文件；直接读平台接口，不依赖个人 Token。
    COOKIE_FILE="${LOOPFORGE_COOKIE_FILE:-/tmp/aimttts-lf-cookies}"
    ENGINE="${2:-}"
    if [ -z "$ENGINE" ]; then
      echo "可用引擎: codebuddy codex claude-code opencode cursor agy kimi pi dsh zcode"
      exit 0
    fi
    curl -s --max-time 8 -b "$COOKIE_FILE" \
      "http://127.0.0.1:8090/api/assistant/cli-install?engine=${ENGINE}"
    echo
    ;;
  *)
    usage
    exit 1
    ;;
esac
