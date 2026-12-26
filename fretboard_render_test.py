import flet as ft
import resvg_py

svg = """
<svg xmlns="http://www.w3.org/2000/svg"
     width="600" height="150" viewBox="0 0 600 150">
    <rect width="600" height="150" fill="#49301f"/>
    <path d="M 30 30 H 570" stroke="#ffffff" stroke-width="5"/>
    <path d="M 30 60 H 570" stroke="#ffffff" stroke-width="3"/>
    <path d="M 30 90 H 570" stroke="#ffffff" stroke-width="2"/>
    <path d="M 30 120 H 570" stroke="#ffffff" stroke-width="1"/>
</svg>
"""

png_bytes = resvg_py.svg_to_bytes(
    svg_string=svg,
    width=600,
    height=150,
)

def main(page: ft.Page):
    page.title = "Bragi - PNG Bytes Test"
    page.add(
        ft.Image(
            src=png_bytes,
            width=600,
            height=150,
            fit=ft.BoxFit.CONTAIN,
        )
    )

if __name__ == "__main__":
    ft.run(main)
