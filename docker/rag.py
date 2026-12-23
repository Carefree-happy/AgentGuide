#!/usr/bin/env python3

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COMPOSE_FILE = ROOT / "compose.yaml"
BASE = ["docker", "compose", "-f", str(COMPOSE_FILE)]
ALL_PROFILES = ["--profile", "*"]


def run(args, capture=False):
    cmd = BASE + ALL_PROFILES + args
    result = subprocess.run(
        cmd,
        cwd=ROOT,
        text=True,
        capture_output=capture,
    )
    if result.returncode != 0:
        if capture and result.stderr:
            print(result.stderr.strip())
        raise RuntimeError(f"命令执行失败：{' '.join(cmd)}")
    return result.stdout if capture else ""


def load_config():
    raw = run(["config", "--format", "json"], capture=True)
    return json.loads(raw)


def get_services(config):
    result = {}

    for name, item in config["services"].items():
        labels = item.get("labels", {}) or {}
        profiles = item.get("profiles", []) or []
        dependencies = item.get("depends_on", {}) or []

        if isinstance(dependencies, dict):
            dependencies = list(dependencies.keys())

        result[name] = {
            "profiles": profiles,
            "dependencies": dependencies,
            "exclusive": labels.get("com.ragguides.exclusive"),
            "internal": labels.get("com.ragguides.internal") == "true",
        }

    return result


def get_status():
    raw = run(["ps", "--all", "--format", "json"], capture=True)
    raw = raw.strip()

    if not raw:
        return {}

    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            data = [data]
    except json.JSONDecodeError:
        data = [json.loads(line) for line in raw.splitlines() if line.strip()]

    result = {}

    for container in data:
        service = container.get("Service") or container.get("service")
        state = container.get("State") or container.get("state") or "unknown"

        if service:
            result[service] = state.lower()

    return result


def visible_services(services):
    return [
        name for name in services
        if not services[name]["internal"]
    ]


def display(services, status):
    if sys.stdout.isatty():
        print("\033[2J\033[H", end="")
    print("========== RAG Guides Docker 管理器 ==========\n")

    groups = {}

    for name in visible_services(services):
        profiles = services[name]["profiles"]
        group = profiles[0] if profiles else "基础服务"
        groups.setdefault(group, []).append(name)

    index = 1
    number_map = {}

    for group, names in groups.items():
        print(f"\n[{group}]")

        for name in names:
            state = status.get(name, "未创建")
            if state == "running":
                state_text = "运行中"
                color = "\033[32m"
            elif state == "restarting":
                state_text = "重启中"
                color = "\033[33m"
            elif state == "exited":
                state_text = "已停止"
                color = "\033[90m"
            elif state == "paused":
                state_text = "已暂停"
                color = "\033[33m"
            else:
                state_text = "未运行"
                color = "\033[90m"

            reset = "\033[0m"
            print(f"  {index}. {name:<20} {color}[{state_text}]{reset}")
            number_map[str(index)] = name
            index += 1

    print("\n----------------------------------------------")
    print("  1. 启动服务（支持多选，如 1,3）")
    print("  2. 停止服务（支持多选，如 1,3）")
    print("  3. 启动全部（选择一个向量数据库）")
    print("  4. 停止全部")
    print("  5. 刷新状态")
    print("  0. 退出")
    print("----------------------------------------------")

    return number_map


def parse_selection(value, number_map):
    selected = []

    for number in value.split(","):
        number = number.strip()
        if number not in number_map:
            raise ValueError(f"无效编号：{number}")
        selected.append(number_map[number])

    return list(dict.fromkeys(selected))


def start_services(selected, services, status):
    selected_groups = {
        services[name]["exclusive"]
        for name in selected
        if services[name]["exclusive"]
    }

    for group in selected_groups:
        conflicts = [
            name for name in services
            if services[name]["exclusive"] == group
            and name not in selected
            and status.get(name) in ("running", "restarting")
        ]

        if conflicts:
            print(f"\n互斥组 {group} 正在运行：{', '.join(conflicts)}")
            print("先停止冲突服务...")
            stop_services(conflicts, services, status)

    print(f"\n启动：{', '.join(selected)}")
    run(["up", "-d"] + selected)


def stop_services(selected, services, status):
    running = {
        name for name in services
        if status.get(name) in ("running", "restarting", "paused")
    }

    visited = set()
    order = []

    def visit(name):
        if name in visited:
            return

        visited.add(name)

        # 先停止依赖当前服务的运行中服务
        for other in running:
            if name in services[other]["dependencies"]:
                visit(other)

        if name in running:
            order.append(name)

    for name in selected:
        visit(name)

    for name in order:
        print(f"停止：{name}")
        run(["stop", name])


def start_all(services, status):
    base = [
        name for name, item in services.items()
        if not item["profiles"] and not item["internal"]
    ]

    groups = {}

    for name, item in services.items():
        if item["exclusive"] and not item["internal"]:
            for profile in item["profiles"]:
                groups.setdefault(profile, set()).add(name)

    print("\n选择向量数据库：")
    profiles = sorted(groups)

    for i, profile in enumerate(profiles, 1):
        print(f"  {i}. {profile}")

    print(f"  {len(profiles) + 1}. 不启动向量数据库")

    choice = input("请选择：").strip()

    if choice == str(len(profiles) + 1):
        selected = base
    elif choice.isdigit() and 1 <= int(choice) <= len(profiles):
        profile = profiles[int(choice) - 1]
        selected = base + [
            name for name, item in services.items()
            if profile in item["profiles"]
        ]
    else:
        print("无效选择。")
        return

    start_services(selected, services, status)


def main():
    if not COMPOSE_FILE.exists():
        print("找不到 compose.yaml")
        return

    try:
        while True:
            config = load_config()
            services = get_services(config)
            status = get_status()
            number_map = display(services, status)

            choice = input("\n请输入操作编号：").strip()

            try:
                if choice == "0":
                    print("退出管理器。")
                    break

                elif choice == "1":
                    value = input("输入服务编号（例如 1,3）：")
                    selected = parse_selection(value, number_map)
                    start_services(selected, services, status)

                elif choice == "2":
                    value = input("输入服务编号（例如 1,3）：")
                    selected = parse_selection(value, number_map)
                    stop_services(selected, services, status)

                elif choice == "3":
                    start_all(services, status)

                elif choice == "4":
                    print("停止本项目全部服务...")
                    run(["stop"])

                elif choice == "5":
                    pass

                else:
                    print("无效操作。")

            except (ValueError, RuntimeError) as exc:
                print(f"\n操作失败：{exc}")

            input("\n按回车返回菜单...")
            if sys.stdout.isatty():
                print("\033[3J\033[2J\033[H", end="", flush=True)
    except KeyboardInterrupt:
        print("\n已退出。")


if __name__ == "__main__":
    main()
