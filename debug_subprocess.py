import subprocess, os

INPUT_DIR = r"d:\datastruct\算法与设计\Course_design\课程设计相关材料\数据集"
EXE = r"main.exe"

# 简单测试 - 直接读stdout
input_path = os.path.join(INPUT_DIR, "case001.in")
print("exe exists:", os.path.exists(EXE))
print("input exists:", os.path.exists(input_path))

result = subprocess.run([EXE], stdin=open(input_path, 'r'), capture_output=True, text=True, timeout=10, cwd=r"d:\datastruct\算法与设计\Course_design\课程设计相关材料\solution")
print("stdout:", repr(result.stdout[:200]))
print("stderr:", repr(result.stderr))
print("returncode:", result.returncode)
