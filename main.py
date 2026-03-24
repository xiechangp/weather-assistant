"""
智能天气与穿搭助手 - CLI 入口

提供持续对话的命令行界面，支持优雅退出和友好的状态提示。
"""

import os
import sys

from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.text import Text
import rich.box

# 加载环境变量（在导入 agent 之前）
load_dotenv()

from agent import WeatherAgent


console = Console()


def check_env_keys():
    """启动前检查必要的环境变量"""
    missing = []

    deepseek_key = os.getenv("DEEPSEEK_API_KEY", "")
    if not deepseek_key or deepseek_key == "your_deepseek_api_key_here":
        missing.append("DEEPSEEK_API_KEY")

    openweather_key = os.getenv("OPENWEATHER_API_KEY", "")
    if not openweather_key or openweather_key == "your_openweather_api_key_here":
        missing.append("OPENWEATHER_API_KEY")

    if missing:
        console.print()
        console.print(Panel(
            Text.from_markup(
                f"[bold red]缺少必要的 API Key 配置！[/bold red]\n\n"
                f"请先复制 [cyan].env.example[/cyan] → [cyan].env[/cyan]，然后填入以下 Key：\n\n"
                + "\n".join(f"  • [yellow]{key}[/yellow]" for key in missing)
                + "\n\n获取方式：\n"
                "  • DeepSeek: https://platform.deepseek.com/\n"
                "  • OpenWeather: https://openweathermap.org/api"
            ),
            title="⚠️ 配置错误",
            border_style="red",
        ))
        sys.exit(1)


def print_welcome():
    """打印欢迎信息"""
    console.print()
    console.print(Panel(
        Text.from_markup(
            "[bold cyan]🌤️  智能天气与穿搭助手[/bold cyan]\n\n"
            "我可以帮你查询任意城市的天气并给出穿搭建议！\n\n"
            "[dim]💡 试试这样问我：[/dim]\n"
            '  • "北京今天天气怎么样？"\n'
            '  • "明天海淀区需要带伞吗？"\n'
            '  • "深圳后天穿什么合适？"\n'
            '  • "成都未来几天天气"\n\n'
            "[dim]📝 输入 [bold]exit[/bold] 或 [bold]quit[/bold] 退出 | "
            "[bold]reset[/bold] 重置对话 | "
            "[bold]Ctrl+C[/bold] 强制退出[/dim]"
        ),
        border_style="cyan",
    ))
    console.print()


def main():
    """主函数：CLI 对话循环"""
    # 1. 检查环境变量
    check_env_keys()

    # 2. 初始化 Agent
    try:
        agent = WeatherAgent()
    except ValueError as e:
        console.print(f"\n[bold red]{e}[/bold red]")
        sys.exit(1)

    # 3. 打印欢迎信息
    print_welcome()

    # 4. 对话循环
    while True:
        try:
            # 读取用户输入
            user_input = console.input("[bold green]You >[/bold green] ").strip()

            # 空输入跳过
            if not user_input:
                continue

            # 退出命令
            if user_input.lower() in ("exit", "quit", "q"):
                console.print("\n[cyan]👋 再见！祝你今天穿搭得体，出行愉快！[/cyan]\n")
                break

            # 重置对话命令
            if user_input.lower() in ("reset", "clear"):
                agent.reset()
                console.print("[yellow]🔄 对话已重置[/yellow]\n")
                continue

            # 状态回调：在终端显示进度
            def on_status(status_text: str):
                console.print(f"  [dim]{status_text}[/dim]")

            # 调用 Agent 获取回复
            response = agent.chat(user_input, on_status=on_status)

            # 渲染 Markdown 格式的回复
            console.print()
            
            # 使用更柔和的样式
            console.print(Panel(
                Markdown(
                    response,
                    justify="left",
                    code_theme="monokai"
                ),
                title="✨ Assistant",
                title_align="left",
                border_style="cyan dim",
                box=rich.box.ROUNDED,
                padding=(1, 3),
            ))
            console.print()

        except KeyboardInterrupt:
            console.print("\n\n[cyan]👋 再见！祝你今天穿搭得体，出行愉快！[/cyan]\n")
            break
        except EOFError:
            console.print("\n\n[cyan]👋 再见！[/cyan]\n")
            break


if __name__ == "__main__":
    main()
