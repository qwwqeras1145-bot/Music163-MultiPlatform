#!/usr/bin/env bash
# ==============================================================================
# 网易云音乐多端下载系统 - 卸载脚本
# 功能：停止并删除 Docker 容器、镜像、数据卷、网络，可选删除项目文件
# 用法：
#   ./uninstall.sh           # 交互式卸载（推荐）
#   ./uninstall.sh -y        # 非交互模式，全部确认
#   ./uninstall.sh --keep-data   # 卸载但保留缓存数据卷
#   ./uninstall.sh --purge       # 彻底卸载，包括项目文件和下载目录
# ==============================================================================

set -euo pipefail

# ---------- 颜色定义 ----------
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# ---------- 项目常量 ----------
PROJECT_NAME="music163"
CONTAINERS=("music163-backend" "music163-web" "music163-nginx")
IMAGES=("deploy-backend" "deploy-web" "music163-backend" "music163-web")
VOLUME="music163-multi-platform_backend-data"
NETWORK="music163-multi-platform_music163-net"
DOWNLOAD_DIR="/var/www/downloads"

# ---------- 默认参数 ----------
ASSUME_YES=false
KEEP_DATA=false
PURGE=false

# ---------- 工具函数 ----------
info()    { echo -e "${BLUE}[INFO]${NC}  $*"; }
success() { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error()   { echo -e "${RED}[ERROR]${NC} $*"; }

confirm() {
    # confirm "提示信息" 默认值(y/n)
    local prompt="$1"
    local default="${2:-n}"
    if [ "$ASSUME_YES" = true ]; then
        return 0
    fi
    local hint
    if [ "$default" = "y" ]; then
        hint="[Y/n]"
    else
        hint="[y/N]"
    fi
    read -r -p "$(echo -e "${CYAN}?${NC} $prompt $hint ")" answer
    answer="${answer:-$default}"
    case "$answer" in
        [Yy]*) return 0 ;;
        *)     return 1 ;;
    esac
}

# ---------- 检查环境 ----------
check_dependencies() {
    info "检查运行环境..."
    if ! command -v docker &> /dev/null; then
        error "未检测到 docker 命令，请先安装 Docker"
        exit 1
    fi
    if ! docker info &> /dev/null; then
        error "Docker 服务未运行或当前用户无权限访问"
        exit 1
    fi
    success "Docker 环境检查通过"
}

# ---------- 定位 docker-compose.yml ----------
find_compose_file() {
    # 优先使用脚本所在目录
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    COMPOSE_FILE="$SCRIPT_DIR/docker-compose.yml"

    if [ -f "$COMPOSE_FILE" ]; then
        info "找到 docker-compose.yml: $COMPOSE_FILE"
        return 0
    fi

    # 尝试当前目录
    if [ -f "./docker-compose.yml" ]; then
        COMPOSE_FILE="$(pwd)/docker-compose.yml"
        info "找到 docker-compose.yml: $COMPOSE_FILE"
        return 0
    fi

    warn "未找到 docker-compose.yml，将直接按容器/镜像名称清理"
    COMPOSE_FILE=""
    return 1
}

# ---------- 停止服务 ----------
stop_services() {
    info "停止并删除 Docker 容器..."

    # 优先使用 docker compose down
    if [ -n "$COMPOSE_FILE" ]; then
        local compose_dir
        compose_dir="$(dirname "$COMPOSE_FILE")"
        if (cd "$compose_dir" && docker compose down --remove-orphans 2>/dev/null); then
            success "docker compose down 执行成功"
            return 0
        else
            warn "docker compose down 执行失败，尝试手动清理容器"
        fi
    fi

    # 手动停止并删除容器
    local stopped=0
    for container in "${CONTAINERS[@]}"; do
        if docker ps -a --format '{{.Names}}' | grep -q "^${container}$"; then
            info "停止容器: $container"
            docker stop "$container" 2>/dev/null || true
            docker rm "$container" 2>/dev/null || true
            stopped=$((stopped + 1))
        fi
    done

    # 清理可能存在的其他相关容器（按标签或名称模糊匹配）
    local extra
    extra=$(docker ps -a --format '{{.Names}}' | grep -i 'music163' || true)
    if [ -n "$extra" ]; then
        while IFS= read -r c; do
            if [[ ! " ${CONTAINERS[*]} " =~ " ${c} " ]]; then
                info "清理额外容器: $c"
                docker stop "$c" 2>/dev/null || true
                docker rm "$c" 2>/dev/null || true
                stopped=$((stopped + 1))
            fi
        done <<< "$extra"
    fi

    if [ "$stopped" -gt 0 ]; then
        success "已停止并删除 $stopped 个容器"
    else
        info "没有找到运行中的相关容器"
    fi
}

# ---------- 删除镜像 ----------
remove_images() {
    info "删除 Docker 镜像..."
    local removed=0

    # 尝试通过 compose 删除构建的镜像
    if [ -n "$COMPOSE_FILE" ]; then
        local compose_dir
        compose_dir="$(dirname "$COMPOSE_FILE")"
        (cd "$compose_dir" && docker compose down --rmi all 2>/dev/null) || true
    fi

    # 手动删除已知镜像
    for image in "${IMAGES[@]}"; do
        if docker image inspect "$image" &> /dev/null; then
            info "删除镜像: $image"
            docker rmi "$image" 2>/dev/null || true
            removed=$((removed + 1))
        fi
    done

    # 模糊匹配删除
    local fuzzy
    fuzzy=$(docker images --format '{{.Repository}}:{{.Tag}}' | grep -i 'music163' || true)
    if [ -n "$fuzzy" ]; then
        while IFS= read -r img; do
            info "删除镜像: $img"
            docker rmi "$img" 2>/dev/null || true
            removed=$((removed + 1))
        done <<< "$fuzzy"
    fi

    # 删除悬空镜像（dangling）
    local dangling
    dangling=$(docker images -f "dangling=true" -q 2>/dev/null || true)
    if [ -n "$dangling" ]; then
        info "清理悬空镜像..."
        docker rmi $dangling 2>/dev/null || true
    fi

    if [ "$removed" -gt 0 ]; then
        success "已删除 $removed 个镜像"
    else
        info "没有找到相关镜像"
    fi
}

# ---------- 删除数据卷 ----------
remove_volumes() {
    if [ "$KEEP_DATA" = true ]; then
        warn "已选择保留数据卷，跳过删除"
        return 0
    fi

    info "删除 Docker 数据卷（缓存数据）..."
    local removed=0

    if docker volume inspect "$VOLUME" &> /dev/null; then
        info "删除数据卷: $VOLUME"
        docker volume rm "$VOLUME" 2>/dev/null || true
        removed=$((removed + 1))
    fi

    # 模糊匹配
    local fuzzy
    fuzzy=$(docker volume ls --format '{{.Name}}' | grep -i 'music163' || true)
    if [ -n "$fuzzy" ]; then
        while IFS= read -r v; do
            if [ "$v" != "$VOLUME" ]; then
                info "删除数据卷: $v"
                docker volume rm "$v" 2>/dev/null || true
                removed=$((removed + 1))
            fi
        done <<< "$fuzzy"
    fi

    if [ "$removed" -gt 0 ]; then
        success "已删除 $removed 个数据卷"
    else
        info "没有找到相关数据卷"
    fi
}

# ---------- 删除网络 ----------
remove_networks() {
    info "删除 Docker 网络..."
    local removed=0

    if docker network inspect "$NETWORK" &> /dev/null; then
        info "删除网络: $NETWORK"
        docker network rm "$NETWORK" 2>/dev/null || true
        removed=$((removed + 1))
    fi

    # 模糊匹配
    local fuzzy
    fuzzy=$(docker network ls --format '{{.Name}}' | grep -i 'music163' || true)
    if [ -n "$fuzzy" ]; then
        while IFS= read -r n; do
            if [ "$n" != "$NETWORK" ]; then
                info "删除网络: $n"
                docker network rm "$n" 2>/dev/null || true
                removed=$((removed + 1))
            fi
        done <<< "$fuzzy"
    fi

    if [ "$removed" -gt 0 ]; then
        success "已删除 $removed 个网络"
    else
        info "没有找到相关网络"
    fi
}

# ---------- 删除下载目录 ----------
remove_download_dir() {
    if [ "$PURGE" != true ]; then
        return 0
    fi
    if [ -d "$DOWNLOAD_DIR" ]; then
        if confirm "是否删除客户端安装包目录 $DOWNLOAD_DIR？" "n"; then
            info "删除目录: $DOWNLOAD_DIR"
            rm -rf "$DOWNLOAD_DIR"
            success "已删除 $DOWNLOAD_DIR"
        fi
    fi
}

# ---------- 删除项目文件 ----------
remove_project_files() {
    if [ "$PURGE" != true ]; then
        return 0
    fi

    local project_dir
    project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

    echo ""
    warn "即将删除项目目录: $project_dir"
    warn "该操作不可恢复！"
    if confirm "确认删除整个项目目录？" "n"; then
        info "删除项目目录: $project_dir"
        # 切到上级目录再删除，避免当前目录被删导致脚本异常
        cd /tmp
        rm -rf "$project_dir"
        success "已删除项目目录"
    else
        info "保留项目目录"
    fi
}

# ---------- 清理 Docker 系统 ----------
docker_system_prune() {
    if confirm "是否执行 docker system prune 清理未使用的资源（镜像/容器/网络/构建缓存）？" "n"; then
        info "执行 Docker 系统清理..."
        docker system prune -f 2>/dev/null || true
        success "Docker 系统清理完成"
    fi
}

# ---------- 打印摘要 ----------
print_summary() {
    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  卸载完成${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""
    echo -e "已执行的操作："
    echo -e "  ${CYAN}✓${NC} 停止并删除 Docker 容器"
    echo -e "  ${CYAN}✓${NC} 删除 Docker 镜像"
    if [ "$KEEP_DATA" = true ]; then
        echo -e "  ${YELLOW}○${NC} 保留数据卷（缓存）"
    else
        echo -e "  ${CYAN}✓${NC} 删除 Docker 数据卷（缓存）"
    fi
    echo -e "  ${CYAN}✓${NC} 删除 Docker 网络"
    if [ "$PURGE" = true ]; then
        echo -e "  ${CYAN}✓${NC} 清理下载目录和项目文件"
    fi
    echo ""
    echo -e "${YELLOW}提示：${NC}"
    echo -e "  如需重新安装，进入项目目录执行："
    echo -e "    ${BLUE}cd deploy && docker compose up -d --build${NC}"
    echo ""
}

# ---------- 解析参数 ----------
usage() {
    cat << EOF
网易云音乐多端下载系统 - 卸载脚本

用法: $(basename "$0") [选项]

选项:
  -y, --yes         非交互模式，全部确认
  --keep-data       保留数据卷（缓存数据）
  --purge           彻底卸载，包括项目文件和下载目录
  -h, --help        显示此帮助信息

示例:
  $(basename "$0")                  # 交互式卸载
  $(basename "$0") -y               # 自动确认卸载
  $(basename "$0") --keep-data      # 卸载但保留缓存
  $(basename "$0") --purge -y       # 彻底卸载（含项目文件）
EOF
}

parse_args() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            -y|--yes)
                ASSUME_YES=true
                shift
                ;;
            --keep-data)
                KEEP_DATA=true
                shift
                ;;
            --purge)
                PURGE=true
                shift
                ;;
            -h|--help)
                usage
                exit 0
                ;;
            *)
                error "未知参数: $1"
                usage
                exit 1
                ;;
        esac
    done
}

# ---------- 主流程 ----------
main() {
    parse_args "$@"

    echo ""
    echo -e "${CYAN}========================================${NC}"
    echo -e "${CYAN}  网易云音乐多端下载系统 - 卸载程序${NC}"
    echo -e "${CYAN}========================================${NC}"
    echo ""

    check_dependencies
    find_compose_file || true

    echo ""
    warn "即将卸载网易云音乐多端下载系统"
    if [ "$PURGE" = true ]; then
        warn "模式：彻底卸载（将删除项目文件）"
    elif [ "$KEEP_DATA" = true ]; then
        warn "模式：保留缓存数据"
    fi
    echo ""

    if ! confirm "确认开始卸载？" "y"; then
        info "已取消卸载"
        exit 0
    fi

    echo ""
    stop_services
    remove_images
    remove_volumes
    remove_networks
    remove_download_dir
    docker_system_prune
    remove_project_files

    print_summary
}

main "$@"
