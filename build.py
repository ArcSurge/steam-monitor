# -*- coding: utf-8 -*-

import os
import sys
import subprocess
from pathlib import Path


def generate_version_info():
    """Generate version_info.txt file based on metadata.py"""
    project_root = Path(__file__).parent.absolute()

    # Import project configuration
    sys.path.insert(0, str(project_root))
    try:
        from metadata import get_project_info
        project_info = get_project_info()
    except ImportError:
        print("Error: Cannot import metadata.py")
        return False

    # Get project information
    version_parts = project_info["version"].split('.')
    major = int(version_parts[0]) if len(version_parts) > 0 else 0
    minor = int(version_parts[1]) if len(version_parts) > 1 else 0
    patch = int(version_parts[2]) if len(version_parts) > 2 else 0
    build = int(version_parts[3]) if len(version_parts) > 3 else 0

    # Generate version info content
    version_info_content = f"""# UTF-8
#
# For more details about fixed file info 'ffi' see:
# http://msdn.microsoft.com/en-us/library/ms646997.aspx
VSVersionInfo(
  ffi=FixedFileInfo(
    # filevers and prodvers should be always a tuple with four items: (1, 2, 3, 4)
    # Set not needed items to zero 0.
    filevers=({major}, {minor}, {patch}, {build}),
    prodvers=({major}, {minor}, {patch}, {build}),
    # Contains a bitmask that specifies the valid bits 'flags'r
    mask=0x3f,
    # Contains a bitmask that specifies the Boolean attributes of the file.
    flags=0x0,
    # The operating system for which this file was designed.
    # 0x4 - NT and there is no need to change it.
    OS=0x40004,
    # The general type of file.
    # 0x1 - the file is an application.
    fileType=0x1,
    # The function of the file.
    # 0x0 - the function is not defined for this fileType
    subtype=0x0,
    # Creation date and time stamp.
    date=(0, 0)
    ),
  kids=[
    StringFileInfo(
      [
      StringTable(
        u'080404B0',
        [StringStruct(u'CompanyName', u'{project_info["author"]}'),
        StringStruct(u'FileDescription', u'{project_info["description"]}'),
        StringStruct(u'FileVersion', u'{project_info["version"]}'),
        StringStruct(u'InternalName', u'{project_info["internal_name"]}'),
        StringStruct(u'LegalCopyright', u'{project_info["copyright"]}'),
        StringStruct(u'OriginalFilename', u'{project_info["original_filename"]}'),
        StringStruct(u'ProductName', u'{project_info["product_name"]}'),
        StringStruct(u'ProductVersion', u'{project_info["version"]}')])
      ]), 
    VarFileInfo([VarStruct(u'Translation', [2052, 1200])])
  ]
)"""

    # Write to file
    version_info_path = project_root.joinpath("version_info.txt")
    try:
        with open(version_info_path, 'w', encoding='utf-8') as f:
            f.write(version_info_content)
        print(f"Successfully generated {version_info_path}")
        return True
    except Exception as e:
        print(f"Error writing version_info.txt: {e}")
        return False


def check_dependencies():
    """检查并安装必要的依赖"""
    try:
        import PyInstaller
        print("PyInstaller 已安装")
    except ImportError:
        print("正在安装 PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "PyInstaller"])

    # 检查项目依赖
    requirements_file = Path(__file__).parent.joinpath("requirements.txt")
    if requirements_file.exists():
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(requirements_file)])
            print("项目依赖已安装")
        except subprocess.CalledProcessError:
            print("警告: 无法安装项目依赖")


def build_executable():
    """构建可执行文件"""
    project_root = Path(__file__).parent.absolute()
    main_script = project_root.joinpath("steam_monitor_gui.py")
    icon_file = project_root.joinpath("icons", "app_icon.ico")

    # 检查必要的文件
    if not main_script.exists():
        print(f"错误: 找不到主程序文件 {main_script}")
        return False

    # 获取项目配置信息
    config_file = project_root.joinpath("metadata.py")
    version = "1.0.0"
    executable_name = f"SteamMonitor-v{version}"
    if config_file.exists():
        try:
            sys.path.insert(0, str(project_root))
            from metadata import EXECUTABLE_NAME
            executable_name = EXECUTABLE_NAME
        except ImportError:
            print("警告: 无法导入项目配置")

    # 生成版本信息文件
    try:
        generate_version_info()
    except Exception as e:
        print(f"警告: 无法生成版本信息文件: {e}")

    # 创建临时目录
    temp_dir = project_root.joinpath("build_temp")
    temp_dir.mkdir(exist_ok=True)

    # 构建 PyInstaller 命令
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", executable_name,
        "--windowed",  # GUI 应用，无控制台窗口
        "--onefile",  # 生成单文件
        "--clean",  # 清理临时文件
        "--distpath", str(project_root.joinpath("dist")),  # 指定输出目录
        "--workpath", str(temp_dir),  # 指定构建目录
        "--specpath", str(temp_dir),  # 指定 spec 文件目录
    ]

    # 尝试使用UPX压缩（如果可用）
    try:
        # 首先检查环境变量UPX_PATH
        upx_path = os.environ.get('UPX_HOME')
        if upx_path and os.path.exists(upx_path):
            # 如果UPX_PATH指向可执行文件，则使用其所在目录
            if os.path.isfile(upx_path):
                cmd.extend(["--upx-dir", os.path.dirname(upx_path)])
            # 如果UPX_PATH指向目录，则直接使用
            elif os.path.isdir(upx_path):
                cmd.extend(["--upx-dir", upx_path])
            cmd.append("--upx-exclude=vcruntime140.dll")
        else:
            # 如果环境变量未设置，尝试通过where命令查找
            result = subprocess.run(["where", "upx"], capture_output=True, text=True, shell=True)
            if result.returncode == 0:
                cmd.append("--upx-exclude=vcruntime140.dll")
    except Exception:
        print("注意: UPX未安装或未找到，跳过压缩")

    # 排除不必要的模块以减小文件大小
    excluded_modules = [
        "tkinter", "unittest", "email", "http", "urllib", "xml",
        "pydoc", "doctest", "argparse", "difflib",
        "pickle", "tarfile", "gzip", "bz2", "lzma"
    ]

    for module in excluded_modules:
        cmd.extend(["--exclude-module", module])

    # 添加图标（如果存在）
    if icon_file.exists():
        cmd.extend(["--icon", str(icon_file)])

    # 添加数据文件
    icons_dir = project_root.joinpath("icons")
    if icons_dir.exists():
        # Windows 使用分号分隔符
        if sys.platform.startswith('win'):
            cmd.extend(["--add-data", f"{icons_dir};icons"])
        else:
            cmd.extend(["--add-data", f"{icons_dir}:icons"])

    # 添加版本信息文件（如果存在）
    version_info_file = project_root.joinpath("version_info.txt")
    if version_info_file.exists():
        cmd.extend(["--version-file", str(version_info_file)])

    # 添加主程序文件
    cmd.append(str(main_script))

    print("执行命令:", " ".join(cmd))

    try:
        subprocess.run(cmd, check=True, cwd=project_root)
        print("打包完成!")
        # 删除临时目录
        import shutil
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
            print("临时文件已清理")
        return True
    except subprocess.CalledProcessError as e:
        print(f"打包过程中出现错误: {e}")
        return False


def show_result():
    """显示结果信息"""
    project_root = Path(__file__).parent.absolute()

    # 获取项目配置信息
    version = "1.0.0"
    config_file = project_root.joinpath("metadata.py")
    executable_name = f"SteamMonitor-v{version}"
    if config_file.exists():
        try:
            sys.path.insert(0, str(project_root))
            from metadata import EXECUTABLE_NAME
            executable_name = EXECUTABLE_NAME
        except ImportError:
            print("警告: 无法导入项目配置")

    exe_file = project_root.joinpath("dist", f"{executable_name}.exe")

    if exe_file.exists():
        size_mb = exe_file.stat().st_size / (1024 * 1024)
        print(f"\n成功生成可执行文件!")
        print(f"文件路径: {exe_file}")
        print(f"文件大小: {size_mb:.1f} MB")
    else:
        print("错误: 未能生成可执行文件")


def main():
    """主函数"""
    print("Steam Monitor 打包工具")
    print("=" * 40)

    # 检查依赖
    check_dependencies()

    # 构建可执行文件
    if build_executable():
        show_result()
        return 0
    else:
        print("打包失败!")
        return 1


if __name__ == "__main__":
    sys.exit(main())
