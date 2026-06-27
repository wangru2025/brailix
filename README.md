# 盲文数学试卷转换工具

这是一个给中文数学试卷用的盲文转换工具。

它基于 [brailix](https://github.com/brailix/brailix) 做二次开发。brailix 本身是一个通用盲文编译器，我们这里主要把它改造成一个更接近实际工作流的工具：拿到 Word 数学试卷，尽量自动拆出里面的公式，翻成通用盲文，再输出阳光盲文专业版比较容易导入的文件。

## 它解决什么问题

学科网上的很多数学试卷，里面有大量公式，但这些公式经常不是普通文本，也不是 Word 原生公式，而是“显示成图片”的对象。

普通盲文软件遇到这种东西经常会翻不出来：

- 数学符号丢失。
- 公式变成未知符号。
- 有些未知符号会直接变成 123456 点。
- 人工一个个重打公式非常慢。

这个工具的目标就是尽量把这件事自动化。

## 它现在能做什么

目前主要支持这种 Word 试卷：

- `.docx` / `.docm`
- 文本部分按中文通用盲文翻译。
- Word 里的 OMML 数学公式可以处理。
- 很多 MathType / Equation OLE 公式可以处理。
- 输出 Unicode 盲文文本，方便人工校对。
- 输出盲文 ASCII `.asc`，方便拿去给阳光盲文专业版导入。
- 同时输出调试文件，方便看公式识别了多少、哪里有警告。

说白了，它现在不是“完美自动出卷”，而是“自动转换大部分，然后人工精修”。

## 它不能做什么

它不是 OCR。

如果试卷里的公式真的是纯截图、纯图片，背后没有 MathType / Word 数学对象，那目前它不能直接识别。后面可以继续加公式 OCR，但这不是当前版本已经完成的能力。

另外，数学盲文规则本身也很复杂。自动结果一定要人工校对，尤其是：

- 几何符号
- 特殊函数
- 分式/根式/上下标很多的公式
- 题干里混着图片、表格、图形说明的地方

## 使用方式

最常用命令：

```powershell
brailix-exam "C:\盲七数学寒假作业（解答题）.docx" -o C:\temp\paper-out -y
```

也可以不写文件路径，程序会问你：

```powershell
brailix-exam
```

默认使用通用盲文：

```powershell
brailix-exam "C:\试卷.docx"
```

如果想临时用现行盲文：

```powershell
brailix-exam "C:\试卷.docx" -p cn_current
```

## 输出文件

假设输入是：

```text
C:\试卷.docx
```

会输出类似这些文件：

```text
试卷.unicode.txt
试卷.asc
试卷.brf
试卷.debug.json
```

各文件用途：

- `.unicode.txt`：Unicode 盲文，适合直接打开检查。
- `.asc`：盲文 ASCII，主要给阳光盲文专业版导入。
- `.brf`：备用 BRF 文件。
- `.debug.json`：调试信息，比如识别到多少公式、有哪些警告。

如果不想生成 `.brf`：

```powershell
brailix-exam "C:\试卷.docx" --no-brf
```

## 阳光盲文专业版

根据目前对阳光盲文专业版目录和手册的简单分析，它比较明确支持的是“盲文 ASCII 文件”导入/导出，也就是 `.asc` 这一类。

所以这个工具优先输出 `.asc`。

`.brf` 也会生成一份，但它主要是备用，不保证阳光一定按 BRF 的概念识别它。因为我没有阳光的加密狗，因此无法进一步测试。

## 安装依赖

开发环境里至少需要这些 Python 依赖：

```powershell
python -m pip install python-docx lxml olefile jieba pypinyin
```

## 开发和测试

只跑这个工具相关测试：

```powershell
python -m pytest tests/exam/test_cli.py -q
```

格式检查：

```powershell
python -m ruff check brailix\exam tests\exam pyproject.toml
```

用真实试卷试跑：

```powershell
python -m brailix.exam.cli "C:\xxx.docx" -o C:\temp\brailix-exam-out --basename sample -y
```

## 项目来源

本项目基于 brailix：

https://github.com/brailix/brailix

原项目许可证是 Apache-2.0，本 fork 继续保留同样许可证。
