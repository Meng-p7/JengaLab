"""Build the JengaLab arXiv LaTeX package from paper.md and vector figures."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
FINAL = HERE.parent
PANDOC = Path(r"C:/Users/rain/AppData/Local/Temp/pandoc/bin/pandoc-3.14/pandoc.exe")

CITATIONS = {
    "Stewart, 2000": ["stewart2000rigid"],
    "Fazeli et al., 2017a,b": ["fazeli2017identifiability", "fazeli2017parameter"],
    "Verscheure et al., 2009": ["verscheure2009multipoint"],
    "Kolev and Todorov, 2015": ["kolev2015physically"],
    "Chen et al., 2018": ["chen2018tactile"],
    "Sundaralingam and Hermans, 2021": ["sundaralingam2021inhand"],
    "MuJoCo developers, 4.1.0": ["mujoco410docs"],
    "Todorov et al., 2012": ["todorov2012mujoco"],
    "Yoon et al., 2023": ["yoon2023comparative"],
    "Wang et al., 2009": ["wang2009robot"],
    "Fazeli et al., 2019": ["fazeli2019see"],
    "Puthuveetil et al., 2025, preprint": ["puthuveetil2025strategic"],
    "Raue et al., 2009": ["raue2009structural"],
    "Wieland et al., 2021": ["wieland2021identifiability"],
    "Zaslavsky, 2013": ["zaslavsky2013matrices"],
    "Gopalan and Ramasubramanian, 2013": ["gopalan2013maximum"],
    "Henderson et al., 2018": ["henderson2018deep"],
    "Colas et al., 2018": ["colas2018seeds"],
    "Agarwal et al., 2021": ["agarwal2021precipice"],
}

PREAMBLE = r"""\documentclass[10pt,letterpaper]{article}

\usepackage[T1]{fontenc}
\usepackage{newtxtext,newtxmath}
\usepackage{sourcesanspro}
\usepackage[margin=1in]{geometry}
\usepackage{microtype}
\usepackage{graphicx}
\usepackage{amsmath}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage{tabularx}
\usepackage{xcolor}
\usepackage{enumitem}
\usepackage{titlesec}
\usepackage[font=small,labelfont=bf]{caption}
\usepackage[numbers,sort&compress]{natbib}
\usepackage[colorlinks=true,linkcolor=blue,citecolor=blue,urlcolor=blue]{hyperref}

\titleformat{\section}{\sffamily\bfseries\large}{}{0pt}{}
\titleformat{\subsection}{\sffamily\bfseries\normalsize}{}{0pt}{}
\titleformat{\subsubsection}{\sffamily\bfseries\normalsize}{}{0pt}{}
\titlespacing*{\section}{0pt}{1.0em}{0.35em}
\titlespacing*{\subsection}{0pt}{0.75em}{0.25em}
\titlespacing*{\subsubsection}{0pt}{0.60em}{0.20em}

\pagestyle{plain}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.32em}
\emergencystretch=1em
\setlist{itemsep=0.12em,topsep=0.30em}
\providecommand{\tightlist}{\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}
\renewcommand{\arraystretch}{1.15}
"""


def latex_escape(text: str) -> str:
    return (
        text.replace("\\", r"\textbackslash{}")
        .replace("&", r"\&")
        .replace("%", r"\%")
        .replace("_", r"\_")
        .replace("#", r"\#")
    )


def replace_citations(text: str) -> str:
    def repl(match: re.Match[str]) -> str:
        parts = [part.strip() for part in match.group(1).split(";")]
        keys: list[str] = []
        for part in parts:
            if part not in CITATIONS:
                return match.group(0)
            keys.extend(CITATIONS[part])
        return r"\cite{" + ",".join(keys) + "}"

    return re.sub(r"\[([^\]]+)\]", repl, text)


def replace_figures(text: str) -> str:
    pattern = re.compile(
        r"!\[Figure (\d+)\.[^\]]*\]\(figures/([^)]+\.png)\)\n\n"
        r"\*\*Figure \1\.\*\* ([^\n]+)",
        flags=re.MULTILINE,
    )

    def repl(match: re.Match[str]) -> str:
        number, filename, caption = match.groups()
        stem = Path(filename).stem
        caption = latex_escape(caption.strip())
        return (
            "\\begin{figure}[t]\n"
            "\\centering\n"
            f"\\includegraphics[width=\\linewidth]{{figures/{stem}.pdf}}\n"
            f"\\caption{{{caption}}}\n"
            f"\\label{{fig:{stem}}}\n"
            "\\end{figure}"
        )

    text, count = pattern.subn(repl, text)
    if count != 12:
        raise RuntimeError(f"Expected 12 figure blocks, converted {count}")
    return text


def extract_front_matter(text: str) -> tuple[str, str, str, str]:
    title_match = re.search(r"^#\s+(.+)$", text, flags=re.MULTILINE)
    if title_match is None:
        raise RuntimeError("Missing paper title")
    title = title_match.group(1).strip()
    abstract_match = re.search(r"## Abstract\s+(.*?)\n\n\*\*Keywords:\*\*\s*([^\n]+)", text, flags=re.DOTALL)
    if abstract_match is None:
        raise RuntimeError("Missing abstract or keywords")
    abstract = abstract_match.group(1).strip()
    keywords = abstract_match.group(2).strip()
    body = text[title_match.end() :]
    body = re.sub(r"^\*\*Manuscript draft[^\n]+\n?", "", body, flags=re.MULTILINE)
    body = re.sub(r"^\*\*Scope:[^\n]+\n?", "", body, flags=re.MULTILINE)
    body = re.sub(r"## Abstract\s+.*?\n\n\*\*Keywords:\*\*[^\n]+\n?", "", body, count=1, flags=re.DOTALL)
    body = body.split("## References", 1)[0]
    return title, abstract, keywords, body


def main() -> None:
    if not PANDOC.exists():
        raise FileNotFoundError(f"Pandoc not found: {PANDOC}")
    figures_out = HERE / "figures"
    figures_out.mkdir(parents=True, exist_ok=True)
    for pdf in sorted((FINAL / "figures").glob("fig*.pdf")):
        shutil.copy2(pdf, figures_out / pdf.name)
    shutil.copy2(FINAL / "references.bib", HERE / "references.bib")

    text = (FINAL / "paper.md").read_text(encoding="utf-8")
    title, abstract, keywords, body = extract_front_matter(text)
    body = replace_figures(body)
    body = replace_citations(body)
    body = re.sub(r"^(#{2,3})\s+\d+(?:\.\d+)*\.?\s+", r"\1 ", body, flags=re.MULTILINE)
    body = re.sub(r"\n{3,}", "\n\n", body).strip() + "\n"
    (HERE / "body.md").write_text(body, encoding="utf-8")
    subprocess.run(
        [
            str(PANDOC),
            str(HERE / "body.md"),
            "--from=markdown+tex_math_dollars+pipe_tables+raw_tex",
            "--to=latex",
            "--shift-heading-level-by=-1",
            "--output",
            str(HERE / "body.tex"),
        ],
        check=True,
    )
    body_tex = (HERE / "body.tex").read_text(encoding="utf-8")
    body_tex = body_tex.replace(
        r"p{(\linewidth - 4\tabcolsep) * \real{0.3333}}", r"p{0.30\linewidth}"
    )
    body_tex = body_tex.replace(
        r"p{(\linewidth - 2\tabcolsep) * \real{0.5000}}", r"p{0.48\linewidth}"
    )
    body_tex = body_tex.replace(r"{\def\LTcaptype{none} % do not increment counter", "{%")
    body_tex = body_tex.replace("maximum/geometric/minimum", "maximum, geometric, and minimum")
    title_tex = latex_escape(title)
    abstract = re.sub(r"`([^`]+)`", r"\\texttt{\1}", abstract)
    main = (
        PREAMBLE
        + "\n\\hypersetup{\n"
        + f"  pdftitle={{{title_tex}}},\n"
        + "  pdfauthor={Meng Xiang},\n"
        + "}\n\n\\begin{document}\n"
        + "\\begin{flushleft}\n"
        + "{\\sffamily\\bfseries\\fontsize{14}{17}\\selectfont "
        + title_tex
        + "\\par}\n\\vspace{0.55em}\n{Meng Xiang\\par}\n{\\small East China University of Science and Technology\\par}\n\\end{flushleft}\n\\vspace{0.65em}\n\n"
        + "\\noindent{\\sffamily\\bfseries Abstract}\\par\n\\noindent\n"
        + abstract
        + "\n\n\\noindent\\textbf{Keywords:} "
        + keywords
        + "\n\n"
        + body_tex
        + "\n\\clearpage\n\\bibliographystyle{plainnat}\n\\bibliography{references}\n\n\\end{document}\n"
    )
    (HERE / "main.tex").write_text(main, encoding="utf-8")
    print(f"wrote {HERE / 'main.tex'}")


if __name__ == "__main__":
    main()
