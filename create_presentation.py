"""
create_presentation.py

This script generates a professional, minimalist 11-slide PowerPoint presentation
for the Trendline project using the python-pptx library.

Presentation Details:
- Project Name: Trendline
- Presenter: Hassan Mansoor
- Date: October 2026
- Slides: 11 slides covering all user requirements including dedicated security architecture
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE


# ---------------------------------------------------------------------------
# Global Color Palette (Minimalist, Professional Modern Tech)
# ---------------------------------------------------------------------------
COLOR_BACKGROUND = RGBColor(248, 250, 252)       # Light slate tint
COLOR_CARD_BACKGROUND = RGBColor(255, 255, 255)  # Clean white card
COLOR_CARD_BORDER = RGBColor(226, 232, 240)      # Subtle light gray border
COLOR_CARD_HIGHLIGHT = RGBColor(239, 246, 255)   # Light blue tint for callouts

COLOR_PRIMARY_TEXT = RGBColor(15, 23, 42)        # Slate 900 for headings
COLOR_SECONDARY_TEXT = RGBColor(71, 85, 105)     # Slate 600 for body text
COLOR_MUTED_TEXT = RGBColor(148, 163, 184)       # Slate 400 for footers/metadata

COLOR_ACCENT_BLUE = RGBColor(37, 99, 235)        # Brand blue (Primary action)
COLOR_ACCENT_NAVY = RGBColor(30, 58, 138)        # Deep navy blue
COLOR_ACCENT_TEAL = RGBColor(13, 148, 136)       # Teal for metrics and success
COLOR_ACCENT_AMBER = RGBColor(217, 119, 6)       # Amber for challenges
COLOR_ACCENT_RED = RGBColor(220, 38, 38)         # Red tone for security / alerts

FONT_TITLE = "Segoe UI"
FONT_BODY = "Segoe UI"
TOTAL_SLIDE_COUNT = 11


def create_blank_slide(presentation):
    """
    Creates a new blank slide with the custom light background color.
    """
    blank_slide_layout = presentation.slide_layouts[6]
    slide = presentation.slides.add_slide(blank_slide_layout)

    # Add a full-screen background rectangle to ensure consistent minimalist color
    background_shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(0),
        Inches(0),
        presentation.slide_width,
        presentation.slide_height
    )
    background_shape.fill.solid()
    background_shape.fill.fore_color.rgb = COLOR_BACKGROUND
    background_shape.line.fill.background()  # No border line

    return slide


def add_slide_header(slide, category_tag, slide_title, slide_subtitle):
    """
    Adds a standardized clean header to content slides.
    """
    # Category tag badge (e.g., 'SYSTEM ARCHITECTURE')
    tag_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.45), Inches(8.0), Inches(0.35))
    tag_text_frame = tag_box.text_frame
    tag_text_frame.word_wrap = True
    tag_paragraph = tag_text_frame.paragraphs[0]
    tag_paragraph.text = category_tag.upper()
    tag_paragraph.font.name = FONT_TITLE
    tag_paragraph.font.size = Pt(10)
    tag_paragraph.font.bold = True
    tag_paragraph.font.color.rgb = COLOR_ACCENT_BLUE

    # Main slide title
    title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.75), Inches(11.0), Inches(0.6))
    title_text_frame = title_box.text_frame
    title_text_frame.word_wrap = True
    title_paragraph = title_text_frame.paragraphs[0]
    title_paragraph.text = slide_title
    title_paragraph.font.name = FONT_TITLE
    title_paragraph.font.size = Pt(22)
    title_paragraph.font.bold = True
    title_paragraph.font.color.rgb = COLOR_PRIMARY_TEXT

    # Subtitle / description
    subtitle_box = slide.shapes.add_textbox(Inches(0.8), Inches(1.35), Inches(11.5), Inches(0.45))
    subtitle_text_frame = subtitle_box.text_frame
    subtitle_text_frame.word_wrap = True
    subtitle_paragraph = subtitle_text_frame.paragraphs[0]
    subtitle_paragraph.text = slide_subtitle
    subtitle_paragraph.font.name = FONT_BODY
    subtitle_paragraph.font.size = Pt(13)
    subtitle_paragraph.font.color.rgb = COLOR_SECONDARY_TEXT


def add_slide_footer(slide, current_slide_number, total_slide_count=TOTAL_SLIDE_COUNT):
    """
    Adds a subtle, minimalist footer with project name, presenter, and slide number.
    """
    footer_box = slide.shapes.add_textbox(Inches(0.8), Inches(7.0), Inches(11.733), Inches(0.35))
    footer_text_frame = footer_box.text_frame
    footer_paragraph = footer_text_frame.paragraphs[0]
    footer_paragraph.text = f"Trendline — Autonomous Intelligence Platform   |   Hassan Mansoor   |   October 2026   |   Slide {current_slide_number} of {total_slide_count}"
    footer_paragraph.font.name = FONT_BODY
    footer_paragraph.font.size = Pt(9)
    footer_paragraph.font.color.rgb = COLOR_MUTED_TEXT


def add_card_box(slide, left_inch, top_inch, width_inch, height_inch, fill_color=COLOR_CARD_BACKGROUND, border_color=COLOR_CARD_BORDER):
    """
    Creates a rounded card container with a subtle border for organizing content cleanly.
    """
    card_shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left_inch),
        Inches(top_inch),
        Inches(width_inch),
        Inches(height_inch)
    )
    card_shape.fill.solid()
    card_shape.fill.fore_color.rgb = fill_color
    card_shape.line.color.rgb = border_color
    card_shape.line.width = Pt(1)
    return card_shape


# ---------------------------------------------------------------------------
# Slide 1: Title Slide
# ---------------------------------------------------------------------------
def build_slide_1(presentation):
    slide = create_blank_slide(presentation)

    # Decorative minimalist accent line at the top
    top_bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(0.8),
        Inches(1.8),
        Inches(1.2),
        Inches(0.08)
    )
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = COLOR_ACCENT_BLUE
    top_bar.line.fill.background()

    # Small top badge
    badge_box = slide.shapes.add_textbox(Inches(0.8), Inches(2.05), Inches(8.0), Inches(0.4))
    badge_frame = badge_box.text_frame
    badge_p = badge_frame.paragraphs[0]
    badge_p.text = "AUTONOMOUS OSINT & NEWS MINING ENGINE"
    badge_p.font.name = FONT_TITLE
    badge_p.font.size = Pt(12)
    badge_p.font.bold = True
    badge_p.font.color.rgb = COLOR_ACCENT_BLUE

    # Main Project Title
    title_box = slide.shapes.add_textbox(Inches(0.8), Inches(2.4), Inches(11.5), Inches(1.3))
    title_frame = title_box.text_frame
    title_p = title_frame.paragraphs[0]
    title_p.text = "Trendline"
    title_p.font.name = FONT_TITLE
    title_p.font.size = Pt(54)
    title_p.font.bold = True
    title_p.font.color.rgb = COLOR_PRIMARY_TEXT

    # Subtitle
    sub_box = slide.shapes.add_textbox(Inches(0.8), Inches(3.8), Inches(10.5), Inches(1.0))
    sub_frame = sub_box.text_frame
    sub_frame.word_wrap = True
    sub_p = sub_frame.paragraphs[0]
    sub_p.text = "Multi-Source Intelligence Harvesting, Automated Semantic Clustering, and Local Vision-Language Model Synthesis"
    sub_p.font.name = FONT_BODY
    sub_p.font.size = Pt(18)
    sub_p.font.color.rgb = COLOR_SECONDARY_TEXT

    # Metadata Card at the bottom left
    add_card_box(slide, 0.8, 5.2, 5.5, 1.4, fill_color=COLOR_CARD_BACKGROUND)
    meta_box = slide.shapes.add_textbox(Inches(1.0), Inches(5.35), Inches(5.1), Inches(1.1))
    meta_frame = meta_box.text_frame

    meta_p1 = meta_frame.paragraphs[0]
    meta_p1.text = "Presenter:"
    meta_p1.font.name = FONT_BODY
    meta_p1.font.size = Pt(11)
    meta_p1.font.color.rgb = COLOR_MUTED_TEXT

    meta_p2 = meta_frame.add_paragraph()
    meta_p2.text = "Hassan Mansoor"
    meta_p2.font.name = FONT_TITLE
    meta_p2.font.size = Pt(16)
    meta_p2.font.bold = True
    meta_p2.font.color.rgb = COLOR_PRIMARY_TEXT

    meta_p3 = meta_frame.add_paragraph()
    meta_p3.text = "Project Lead & Lead Engineer   |   October 2026"
    meta_p3.font.name = FONT_BODY
    meta_p3.font.size = Pt(11)
    meta_p3.font.color.rgb = COLOR_SECONDARY_TEXT

    # Quick highlight pill on the bottom right
    add_card_box(slide, 6.7, 5.2, 5.8, 1.4, fill_color=COLOR_CARD_HIGHLIGHT, border_color=COLOR_ACCENT_BLUE)
    pill_box = slide.shapes.add_textbox(Inches(6.9), Inches(5.4), Inches(5.4), Inches(1.0))
    pill_frame = pill_box.text_frame
    pill_frame.word_wrap = True
    pill_p1 = pill_frame.paragraphs[0]
    pill_p1.text = "Core Innovation Highlight"
    pill_p1.font.name = FONT_TITLE
    pill_p1.font.size = Pt(11)
    pill_p1.font.bold = True
    pill_p1.font.color.rgb = COLOR_ACCENT_BLUE

    pill_p2 = pill_frame.add_paragraph()
    pill_p2.text = "Headless Playwright browser automation with CDP session injection, prompt injection defenses, and offline local LLM inference."
    pill_p2.font.name = FONT_BODY
    pill_p2.font.size = Pt(11)
    pill_p2.font.color.rgb = COLOR_PRIMARY_TEXT


# ---------------------------------------------------------------------------
# Slide 2: Agenda & Presentation Roadmap
# ---------------------------------------------------------------------------
def build_slide_2(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="Executive Roadmap",
        slide_title="Presentation Agenda",
        slide_subtitle="Four comprehensive pillars covering motivation, architecture, pipeline execution, security, and results."
    )
    add_slide_footer(slide, 2)

    agenda_items = [
        {
            "num": "01",
            "title": "Problem Statement & Project Objectives",
            "desc": "Challenges in manual OSINT gathering, information fragmentation across 60+ regional portals, and our 3 core system targets."
        },
        {
            "num": "02",
            "title": "System Architecture & Technology Stack",
            "desc": "End-to-end data flow: React telemetry UI, FastAPI async orchestration, parallel Playwright workers, and local vLLM pipeline."
        },
        {
            "num": "03",
            "title": "Methodology, Pipeline & Engineering Challenges",
            "desc": "4-stage pipeline execution: RSS harvesting, X.com trend mining, HDBSCAN clustering, headless cookies, and proxy split-routing."
        },
        {
            "num": "04",
            "title": "Security Architecture, Results & Roadmap",
            "desc": "Prompt injection defenses, token stripping, local data privacy, live metrics (60+ sources, 20-40s runs), and future milestones."
        }
    ]

    card_width = 5.7
    card_height = 2.25

    positions = [
        (0.8, 2.0),
        (6.8, 2.0),
        (0.8, 4.5),
        (6.8, 4.5)
    ]

    for index, item in enumerate(agenda_items):
        left_pos, top_pos = positions[index]
        add_card_box(slide, left_pos, top_pos, card_width, card_height)

        text_box = slide.shapes.add_textbox(Inches(left_pos + 0.3), Inches(top_pos + 0.25), Inches(card_width - 0.6), Inches(card_height - 0.5))
        frame = text_box.text_frame
        frame.word_wrap = True

        p_num = frame.paragraphs[0]
        p_num.text = item["num"]
        p_num.font.name = FONT_TITLE
        p_num.font.size = Pt(18)
        p_num.font.bold = True
        p_num.font.color.rgb = COLOR_ACCENT_BLUE

        p_title = frame.add_paragraph()
        p_title.text = item["title"]
        p_title.font.name = FONT_TITLE
        p_title.font.size = Pt(14)
        p_title.font.bold = True
        p_title.font.color.rgb = COLOR_PRIMARY_TEXT
        p_title.space_before = Pt(4)
        p_title.space_after = Pt(4)

        p_desc = frame.add_paragraph()
        p_desc.text = item["desc"]
        p_desc.font.name = FONT_BODY
        p_desc.font.size = Pt(11)
        p_desc.font.color.rgb = COLOR_SECONDARY_TEXT


# ---------------------------------------------------------------------------
# Slide 3: Problem and Objectives
# ---------------------------------------------------------------------------
def build_slide_3(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="The Context & Motivation",
        slide_title="Problem Statement & Core Objectives",
        slide_subtitle="Why automated intelligence harvesting matters before diving into technical implementation."
    )
    add_slide_footer(slide, 3)

    # Left Column: The Problem
    add_card_box(slide, 0.8, 2.0, 5.7, 4.75)
    left_box = slide.shapes.add_textbox(Inches(1.1), Inches(2.2), Inches(5.1), Inches(4.3))
    left_frame = left_box.text_frame
    left_frame.word_wrap = True

    p_tag1 = left_frame.paragraphs[0]
    p_tag1.text = "THE PROBLEM WE SOLVED"
    p_tag1.font.name = FONT_TITLE
    p_tag1.font.size = Pt(11)
    p_tag1.font.bold = True
    p_tag1.font.color.rgb = COLOR_ACCENT_RED

    p_title1 = left_frame.add_paragraph()
    p_title1.text = "Manual OSINT Gathering Is Broken"
    p_title1.font.name = FONT_TITLE
    p_title1.font.size = Pt(16)
    p_title1.font.bold = True
    p_title1.font.color.rgb = COLOR_PRIMARY_TEXT
    p_title1.space_after = Pt(8)

    problems = [
        ("Information Fragmentation:", "Analysts manually monitor 60+ disparate regional and international news portals, leading to missed breaking stories and analyst fatigue."),
        ("Fast-Moving Social Signals:", "Social media platforms (X.com) break trends hours before editorial coverage, but strict bot protections and login walls prevent easy automated tracking."),
        ("Lack of Semantic Synthesis:", "Raw articles are siloed. Analysts spend hours grouping duplicate reports and drafting boolean search queries for research teams.")
    ]

    for label, desc in problems:
        p_item = left_frame.add_paragraph()
        p_item.text = f"•  {label} "
        p_item.font.name = FONT_BODY
        p_item.font.size = Pt(11)
        p_item.font.bold = True
        p_item.font.color.rgb = COLOR_PRIMARY_TEXT
        p_item.space_before = Pt(6)

        p_desc = left_frame.add_paragraph()
        p_desc.text = f"    {desc}"
        p_desc.font.name = FONT_BODY
        p_desc.font.size = Pt(10.5)
        p_desc.font.color.rgb = COLOR_SECONDARY_TEXT

    # Right Column: The Objectives
    add_card_box(slide, 6.8, 2.0, 5.7, 4.75)
    right_box = slide.shapes.add_textbox(Inches(7.1), Inches(2.2), Inches(5.1), Inches(4.3))
    right_frame = right_box.text_frame
    right_frame.word_wrap = True

    p_tag2 = right_frame.paragraphs[0]
    p_tag2.text = "OUR CONCRETE GOALS"
    p_tag2.font.name = FONT_TITLE
    p_tag2.font.size = Pt(11)
    p_tag2.font.bold = True
    p_tag2.font.color.rgb = COLOR_ACCENT_TEAL

    p_title2 = right_frame.add_paragraph()
    p_title2.text = "Three Measurable System Targets"
    p_title2.font.name = FONT_TITLE
    p_title2.font.size = Pt(16)
    p_title2.font.bold = True
    p_title2.font.color.rgb = COLOR_PRIMARY_TEXT
    p_title2.space_after = Pt(8)

    goals = [
        ("Goal 1: Autonomous Multi-Source Ingest", "Fetch and normalize intelligence from 60+ portals and live social media trends simultaneously in under 60 seconds."),
        ("Goal 2: Unsupervised Cross-Source Clustering", "Group duplicate and overlapping narratives automatically across outlets using statistical TF-IDF / HDBSCAN without human intervention."),
        ("Goal 3: Zero-Leakage Boolean Synthesis", "Generate structured boolean query packs and intelligence summaries using a local vision-language model (vLLM) with 100% data privacy.")
    ]

    for label, desc in goals:
        p_item = right_frame.add_paragraph()
        p_item.text = f"✓  {label}"
        p_item.font.name = FONT_BODY
        p_item.font.size = Pt(11)
        p_item.font.bold = True
        p_item.font.color.rgb = COLOR_PRIMARY_TEXT
        p_item.space_before = Pt(6)

        p_desc = right_frame.add_paragraph()
        p_desc.text = f"    {desc}"
        p_desc.font.name = FONT_BODY
        p_desc.font.size = Pt(10.5)
        p_desc.font.color.rgb = COLOR_SECONDARY_TEXT


# ---------------------------------------------------------------------------
# Slide 4: Project Overview
# ---------------------------------------------------------------------------
def build_slide_4(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="Platform Scope",
        slide_title="Project Overview: Trendline at a Glance",
        slide_subtitle="An autonomous, privacy-first intelligence platform bridging real-time web mining and local AI."
    )
    add_slide_footer(slide, 4)

    # Top Banner: One-line description
    add_card_box(slide, 0.8, 2.0, 11.733, 1.25, fill_color=COLOR_CARD_HIGHLIGHT, border_color=COLOR_ACCENT_BLUE)
    banner_box = slide.shapes.add_textbox(Inches(1.1), Inches(2.1), Inches(11.1), Inches(1.0))
    banner_frame = banner_box.text_frame
    banner_frame.word_wrap = True

    b_p1 = banner_frame.paragraphs[0]
    b_p1.text = "THE ONE-LINE SUMMARY"
    b_p1.font.name = FONT_TITLE
    b_p1.font.size = Pt(10)
    b_p1.font.bold = True
    b_p1.font.color.rgb = COLOR_ACCENT_BLUE

    b_p2 = banner_frame.add_paragraph()
    b_p2.text = "Trendline is an autonomous, on-premise OSINT engine that continuously harvests news from 60+ portals, drives parallel headless browsers to mine X.com trends, statistically clusters emerging narratives, and synthesizes boolean research queries via local LLMs."
    b_p2.font.name = FONT_BODY
    b_p2.font.size = Pt(12)
    b_p2.font.bold = True
    b_p2.font.color.rgb = COLOR_PRIMARY_TEXT

    # 3 Feature Pillars
    pillar_width = 3.65
    pillar_height = 3.3
    pillars = [
        {
            "tag": "TARGET USERS",
            "title": "Who It's Built For",
            "items": [
                "OSINT & Geopolitical Analysts requiring multi-region coverage.",
                "Investigative Journalists tracking fast-developing social trends.",
                "Enterprise Risk & Threat Intel teams operating in privacy-restricted environments."
            ]
        },
        {
            "tag": "CORE CAPABILITIES",
            "title": "Autonomous Harvesting",
            "items": [
                "60+ Pre-configured RSS/HTTP news outlets (South Asia, Global, Defense).",
                "Concurrent multi-browser X.com scraping via Playwright CDP.",
                "Configurable scheduled runs (e.g., hourly) with quiet hours management."
            ]
        },
        {
            "tag": "INTELLIGENCE ENGINE",
            "title": "AI & Export Suite",
            "items": [
                "Unsupervised density-based clustering across all sources.",
                "Local vLLM integration (Qwen3-14B) for private query synthesis.",
                "Live telemetry UI, keyword search, and one-click filtered CSV exports."
            ]
        }
    ]

    left_offsets = [0.8, 4.84, 8.88]
    for idx, pillar in enumerate(pillars):
        left_pos = left_offsets[idx]
        add_card_box(slide, left_pos, 3.45, pillar_width, pillar_height)

        p_box = slide.shapes.add_textbox(Inches(left_pos + 0.25), Inches(3.6), Inches(pillar_width - 0.5), Inches(pillar_height - 0.5))
        p_frame = p_box.text_frame
        p_frame.word_wrap = True

        p_tag = p_frame.paragraphs[0]
        p_tag.text = pillar["tag"]
        p_tag.font.name = FONT_TITLE
        p_tag.font.size = Pt(10)
        p_tag.font.bold = True
        p_tag.font.color.rgb = COLOR_ACCENT_BLUE

        p_title = p_frame.add_paragraph()
        p_title.text = pillar["title"]
        p_title.font.name = FONT_TITLE
        p_title.font.size = Pt(13)
        p_title.font.bold = True
        p_title.font.color.rgb = COLOR_PRIMARY_TEXT
        p_title.space_after = Pt(6)

        for item_text in pillar["items"]:
            p_bullet = p_frame.add_paragraph()
            p_bullet.text = f"• {item_text}"
            p_bullet.font.name = FONT_BODY
            p_bullet.font.size = Pt(10.5)
            p_bullet.font.color.rgb = COLOR_SECONDARY_TEXT
            p_bullet.space_before = Pt(4)


# ---------------------------------------------------------------------------
# Slide 5: System Architecture Diagram
# ---------------------------------------------------------------------------
def build_slide_5(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="System Blueprint",
        slide_title="End-to-End System Architecture",
        slide_subtitle="Modular 4-tier pipeline illustrating asynchronous data ingestion, machine learning, and UI telemetry."
    )
    add_slide_footer(slide, 5)

    tiers = [
        {
            "tier": "TIER 1: PRESENTATION & CONTROL",
            "title": "React 19 Frontend + WebSocket",
            "tech": "React 19 • TypeScript • Tailwind CSS • Vite",
            "details": [
                "Real-time pipeline monitoring with WebSocket telemetry",
                "Source filtering, query search & CSV report downloads",
                "Credential & cookie configuration management console"
            ],
            "accent": COLOR_ACCENT_BLUE
        },
        {
            "tier": "TIER 2: ORCHESTRATION & STORAGE",
            "title": "FastAPI Async Engine & SQLite",
            "tech": "FastAPI • Python Asyncio • SQLite3 • Uvicorn",
            "details": [
                "Background pipeline runner & job queue orchestration",
                "Cookie storage manager with CDP session state export",
                "Relational run telemetry, keyword archive, and user auth"
            ],
            "accent": COLOR_ACCENT_NAVY
        },
        {
            "tier": "TIER 3: DATA INGESTION ENGINE",
            "title": "Parallel Scrapers & Headless Browsers",
            "tech": "browser-use • Playwright CDP • Chrome • HTTPX",
            "details": [
                "60+ Async RSS/HTTP news scrapers with auto-retry",
                "Up to 8 concurrent headless Chrome instances for X.com",
                "Session injection bypasses login walls & bot detection"
            ],
            "accent": COLOR_ACCENT_TEAL
        },
        {
            "tier": "TIER 4: INTELLIGENCE & SYNTHESIS",
            "title": "Clustering & Local Vision-Language Model",
            "tech": "SentenceTransformer • HDBSCAN / TF-IDF • vLLM (Qwen3-14B)",
            "details": [
                "Hybrid dense semantic embeddings with domain locality guardrails",
                "Local high-throughput vLLM server (100% offline & private)",
                "Generates structured boolean queries & topic syntheses"
            ],
            "accent": COLOR_ACCENT_AMBER
        }
    ]

    card_width = 5.7
    card_height = 2.25
    coords = [
        (0.8, 2.0),
        (6.8, 2.0),
        (0.8, 4.45),
        (6.8, 4.45)
    ]

    for i, t in enumerate(tiers):
        left_pos, top_pos = coords[i]
        add_card_box(slide, left_pos, top_pos, card_width, card_height)

        box = slide.shapes.add_textbox(Inches(left_pos + 0.25), Inches(top_pos + 0.2), Inches(card_width - 0.5), Inches(card_height - 0.4))
        frame = box.text_frame
        frame.word_wrap = True

        p_tier = frame.paragraphs[0]
        p_tier.text = t["tier"]
        p_tier.font.name = FONT_TITLE
        p_tier.font.size = Pt(9.5)
        p_tier.font.bold = True
        p_tier.font.color.rgb = t["accent"]

        p_title = frame.add_paragraph()
        p_title.text = t["title"]
        p_title.font.name = FONT_TITLE
        p_title.font.size = Pt(13)
        p_title.font.bold = True
        p_title.font.color.rgb = COLOR_PRIMARY_TEXT

        p_tech = frame.add_paragraph()
        p_tech.text = t["tech"]
        p_tech.font.name = FONT_BODY
        p_tech.font.size = Pt(9.5)
        p_tech.font.bold = True
        p_tech.font.color.rgb = COLOR_ACCENT_BLUE
        p_tech.space_after = Pt(4)

        for detail in t["details"]:
            p_det = frame.add_paragraph()
            p_det.text = f"• {detail}"
            p_det.font.name = FONT_BODY
            p_det.font.size = Pt(10)
            p_det.font.color.rgb = COLOR_SECONDARY_TEXT


# ---------------------------------------------------------------------------
# Slide 6: Technology Stack & Technical Rationale
# ---------------------------------------------------------------------------
def build_slide_6(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="Engineering Choices",
        slide_title="Technology Stack & Technical Rationale",
        slide_subtitle="Deliberate architectural choices prioritizing concurrency, execution speed, and absolute data privacy."
    )
    add_slide_footer(slide, 6)

    stack_items = [
        {
            "category": "BACKEND RUNTIME",
            "name": "Python 3.12 + FastAPI",
            "why": "FastAPI provides native asynchronous I/O and non-blocking coroutines, crucial for managing 60+ network requests and WebSocket streams simultaneously with negligible overhead."
        },
        {
            "category": "FRONTEND & TELEMETRY",
            "name": "React 19 + TypeScript + Tailwind",
            "why": "Delivers a lightweight, reactive telemetry dashboard. WebSocket hooks push step-by-step pipeline status updates to analysts in real time with sub-10ms render latency."
        },
        {
            "category": "BROWSER AUTOMATION",
            "name": "Playwright CDP + browser-use",
            "why": "Direct Chrome DevTools Protocol integration permits deep control over browser cookies, storage states, network routes, and headless fingerprint evasion across multiple parallel workers."
        },
        {
            "category": "STATISTICAL CLUSTERING",
            "name": "HDBSCAN + SentenceTransformers",
            "why": "Density-based clustering with semantic vectors identifies natural story groups without pre-setting cluster counts, gracefully isolating uncorroborated single scoops as outliers."
        },
        {
            "category": "LOCAL VISION-LLM",
            "name": "vLLM Engine + Qwen3-14B",
            "why": "Enterprise OSINT requires strict operational security. Running Qwen3 locally via vLLM ensures zero external data leakage, high token throughput, and full 32K context handling."
        },
        {
            "category": "STORAGE & CACHING",
            "name": "SQLite + Delta Hashing",
            "why": "Zero-configuration relational persistence with SHA-256 headline history tracking and vector BLOB caching, cutting re-run compute times from minutes down to 20 seconds."
        }
    ]

    card_width = 3.65
    card_height = 2.25

    positions = [
        (0.8, 2.0),
        (4.84, 2.0),
        (8.88, 2.0),
        (0.8, 4.45),
        (4.84, 4.45),
        (8.88, 4.45)
    ]

    for index, item in enumerate(stack_items):
        left_pos, top_pos = positions[index]
        add_card_box(slide, left_pos, top_pos, card_width, card_height)

        box = slide.shapes.add_textbox(Inches(left_pos + 0.25), Inches(top_pos + 0.2), Inches(card_width - 0.5), Inches(card_height - 0.4))
        frame = box.text_frame
        frame.word_wrap = True

        p_cat = frame.paragraphs[0]
        p_cat.text = item["category"]
        p_cat.font.name = FONT_TITLE
        p_cat.font.size = Pt(9.5)
        p_cat.font.bold = True
        p_cat.font.color.rgb = COLOR_ACCENT_BLUE

        p_name = frame.add_paragraph()
        p_name.text = item["name"]
        p_name.font.name = FONT_TITLE
        p_name.font.size = Pt(13)
        p_name.font.bold = True
        p_name.font.color.rgb = COLOR_PRIMARY_TEXT
        p_name.space_after = Pt(4)

        p_why = frame.add_paragraph()
        p_why.text = item["why"]
        p_why.font.name = FONT_BODY
        p_why.font.size = Pt(10)
        p_why.font.color.rgb = COLOR_SECONDARY_TEXT


# ---------------------------------------------------------------------------
# Slide 7: Methodology & Pipeline Flow
# ---------------------------------------------------------------------------
def build_slide_7(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="Core Pipeline Flow",
        slide_title="Methodology: The 4-Phase Intelligence Pipeline",
        slide_subtitle="Step-by-step progression from raw multi-source web scraping to structured boolean queries."
    )
    add_slide_footer(slide, 7)

    phases = [
        {
            "step": "PHASE 01",
            "title": "News Portal Ingestion",
            "desc": "Concurrently crawls 60+ regional & international RSS/HTML portals (Dawn, Tribune, Reuters, Defense outlets). Deduplicates incoming links and standardizes timestamps into uniform Article models."
        },
        {
            "step": "PHASE 02",
            "title": "Social Trend Mining",
            "desc": "Spawns parallel headless Chrome workers via Playwright CDP. Injects saved authentication cookies to scrape real-time X.com trends and correspondent feeds without triggering CAPTCHAs or bans."
        },
        {
            "step": "PHASE 03",
            "title": "HDBSCAN Cluster Synthesis",
            "desc": "Encodes headlines into 384D semantic embeddings. Applies domain locality guardrails (e.g. Quetta vs Karachi isolation) and runs precomputed HDBSCAN to find cohesive multi-source stories."
        },
        {
            "step": "PHASE 04",
            "title": "Local LLM Synthesis",
            "desc": "Passes clustered intelligence summaries to local Qwen3-14B via vLLM. Formulates targeted boolean query strings (e.g. 'Pakistan AND (Inflation OR Economy)') and persists outputs to SQLite & CSV."
        }
    ]

    col_width = 2.7
    col_gap = 0.31
    top_pos = 2.0
    col_height = 4.75

    for idx, ph in enumerate(phases):
        left_pos = 0.8 + idx * (col_width + col_gap)
        add_card_box(slide, left_pos, top_pos, col_width, col_height)

        box = slide.shapes.add_textbox(Inches(left_pos + 0.2), Inches(top_pos + 0.25), Inches(col_width - 0.4), Inches(col_height - 0.5))
        frame = box.text_frame
        frame.word_wrap = True

        p_step = frame.paragraphs[0]
        p_step.text = ph["step"]
        p_step.font.name = FONT_TITLE
        p_step.font.size = Pt(11)
        p_step.font.bold = True
        p_step.font.color.rgb = COLOR_ACCENT_BLUE

        p_title = frame.add_paragraph()
        p_title.text = ph["title"]
        p_title.font.name = FONT_TITLE
        p_title.font.size = Pt(13)
        p_title.font.bold = True
        p_title.font.color.rgb = COLOR_PRIMARY_TEXT
        p_title.space_before = Pt(4)
        p_title.space_after = Pt(8)

        p_desc = frame.add_paragraph()
        p_desc.text = ph["desc"]
        p_desc.font.name = FONT_BODY
        p_desc.font.size = Pt(10.5)
        p_desc.font.color.rgb = COLOR_SECONDARY_TEXT


# ---------------------------------------------------------------------------
# Slide 8: Key Engineering Challenges & Solutions
# ---------------------------------------------------------------------------
def build_slide_8(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="Engineering Solutions",
        slide_title="Key Engineering Challenges & Workarounds",
        slide_subtitle="How we solved headless server authentication, network split-tunneling, and bot detection."
    )
    add_slide_footer(slide, 8)

    challenges = [
        {
            "tag": "CHALLENGE 1: HEADLESS DEPLOYMENTS",
            "title": "Headless Cookie Saving & CDP Injection System",
            "problem": "Headless cloud servers have no graphical display, making interactive X.com login impossible. Furthermore, automated login endpoints trigger aggressive 2FA and bot challenges.",
            "solution": "Built a Cookie Management System with interactive session capture on local machines, exporting authenticated storage states (cookies + local storage) into structured JSON. On headless production servers, Playwright injects this state via CDP before navigating, seamlessly retaining login sessions without human intervention."
        },
        {
            "tag": "CHALLENGE 2: NETWORK ROUTING",
            "title": "VPN & Proxy Split-Routing for Local LLM",
            "problem": "Regional intelligence sites (e.g. Indian news portals) are geo-blocked from local networks and require VPN/proxy routing. However, system-wide VPNs hijack default gateways, cutting off access to the on-premise local vLLM inference server.",
            "solution": "Architected process-level SOCKS5/HTTP proxy routing within Playwright and HTTPX. Only external browser traffic routes through geo-unblocking proxies, while all LLM inference traffic stays strictly on the high-speed local network (127.0.0.1 / LAN), maintaining uninterrupted AI synthesis."
        },
        {
            "tag": "CHALLENGE 3: BOT DETECTION & PROFILE LOCKS",
            "title": "Multi-Worker Concurrency & Evasion",
            "problem": "Running multiple browser workers concurrently against the same Chrome user profile causes SQLite database locking errors. Additionally, X.com redirects automated browsers to onboarding loops.",
            "solution": "Implemented isolated worker context directories with ephemeral browser profiles. Added automated URL redirection detectors that automatically catch onboarding redirects, force navigation to the home feed, and rotate user-agents."
        }
    ]

    card_width = 3.65
    card_height = 4.75
    left_positions = [0.8, 4.84, 8.88]

    for idx, c in enumerate(challenges):
        left_pos = left_positions[idx]
        add_card_box(slide, left_pos, 2.0, card_width, card_height)

        box = slide.shapes.add_textbox(Inches(left_pos + 0.2), Inches(2.2), Inches(card_width - 0.4), Inches(card_height - 0.4))
        frame = box.text_frame
        frame.word_wrap = True

        p_tag = frame.paragraphs[0]
        p_tag.text = c["tag"]
        p_tag.font.name = FONT_TITLE
        p_tag.font.size = Pt(9.5)
        p_tag.font.bold = True
        p_tag.font.color.rgb = COLOR_ACCENT_AMBER

        p_title = frame.add_paragraph()
        p_title.text = c["title"]
        p_title.font.name = FONT_TITLE
        p_title.font.size = Pt(12.5)
        p_title.font.bold = True
        p_title.font.color.rgb = COLOR_PRIMARY_TEXT
        p_title.space_before = Pt(3)
        p_title.space_after = Pt(6)

        p_prob_label = frame.add_paragraph()
        p_prob_label.text = "Obstacle:"
        p_prob_label.font.name = FONT_TITLE
        p_prob_label.font.size = Pt(10)
        p_prob_label.font.bold = True
        p_prob_label.font.color.rgb = COLOR_ACCENT_RED

        p_prob = frame.add_paragraph()
        p_prob.text = c["problem"]
        p_prob.font.name = FONT_BODY
        p_prob.font.size = Pt(10)
        p_prob.font.color.rgb = COLOR_SECONDARY_TEXT
        p_prob.space_after = Pt(6)

        p_sol_label = frame.add_paragraph()
        p_sol_label.text = "Engineering Solution:"
        p_sol_label.font.name = FONT_TITLE
        p_sol_label.font.size = Pt(10)
        p_sol_label.font.bold = True
        p_sol_label.font.color.rgb = COLOR_ACCENT_TEAL

        p_sol = frame.add_paragraph()
        p_sol.text = c["solution"]
        p_sol.font.name = FONT_BODY
        p_sol.font.size = Pt(10)
        p_sol.font.color.rgb = COLOR_SECONDARY_TEXT


# ---------------------------------------------------------------------------
# Slide 9: Security Architecture & Defensive Safeguards (NEW SLIDE)
# ---------------------------------------------------------------------------
def build_slide_9(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="Defensive Engineering",
        slide_title="Security Architecture: Defensive Measures & Guardrails",
        slide_subtitle="Multi-layered defenses protecting local AI models, network sovereignty, and administrative integrity."
    )
    add_slide_footer(slide, 9)

    security_pillars = [
        {
            "tag": "AI SAFETY & PROMPT DEFENSE",
            "title": "Indirect Prompt Injection Sandboxing",
            "accent": COLOR_ACCENT_RED,
            "items": [
                ("XML Boundary Enclosure:", "All scraped headlines, tweets, and snippets are wrapped inside strict <untrusted_intelligence_dossier> sandbox tags, preventing prompt breakout."),
                ("Special Token Neutralization:", "Proactively strips LLM chat template tokens (<|im_start|>, <|im_end|>, [INST], <<SYS>>) that could manipulate model control flow."),
                ("Adversarial Override Filtering:", "Scans and rewrites injection attacks ('ignore previous instructions', 'system override', 'jailbreak mode') to [command-filtered]."),
                ("Fake Role Spoofing Defense:", "Neutralizes fake conversational turn markers ('system:', 'assistant:', 'user:') so web text cannot impersonate system prompts."),
                ("Context Flooding Protection:", "Strict 500-character caps per scraped item prevent context window exhaustion and denial-of-service token buffer attacks.")
            ]
        },
        {
            "tag": "NETWORK & DATA PRIVACY",
            "title": "On-Premise Privacy & Split Routing",
            "accent": COLOR_ACCENT_BLUE,
            "items": [
                ("100% Local Inference (vLLM):", "All reasoning runs locally on private hardware; zero headlines, search queries, or analyst data ever leave the local network."),
                ("Process-Level Proxy Split:", "Geo-unblocking proxies apply strictly to external web crawlers; internal AI server endpoints (127.0.0.1, LAN) are strictly bypassed."),
                ("Ephemeral Browser Profiles:", "Headless Playwright instances run in temporary isolated sandboxes that self-clean to prevent persistent session tracking."),
                ("Anti-Fingerprinting Evasion:", "Rotates user-agents, disables automated browser automation flags, and masks CDP traces to prevent tracking by Cloudflare and bot gateways.")
            ]
        },
        {
            "tag": "APP SECURITY & INTEGRITY",
            "title": "Access Control & Storage Hardening",
            "accent": COLOR_ACCENT_TEAL,
            "items": [
                ("SQL Injection Immunity:", "100% of SQLite database operations utilize prepared parameterized statements (?) with zero raw string interpolation."),
                ("Master Recovery Code UX:", "Account password resets and critical administrative configurations are locked behind an isolated Master Recovery PIN barrier."),
                ("Encrypted Session Storage:", "Authentication cookies and storage states are encrypted in server storage, avoiding plaintext credential exposure in command lines."),
                ("Pydantic v2 Schema Hardening:", "Strict type validation and JSON sanitization on all inbound and outbound API endpoints and LLM outputs.")
            ]
        }
    ]

    card_width = 3.65
    card_height = 4.75
    left_positions = [0.8, 4.84, 8.88]

    for idx, pillar in enumerate(security_pillars):
        left_pos = left_positions[idx]
        add_card_box(slide, left_pos, 2.0, card_width, card_height)

        box = slide.shapes.add_textbox(Inches(left_pos + 0.2), Inches(2.2), Inches(card_width - 0.4), Inches(card_height - 0.4))
        frame = box.text_frame
        frame.word_wrap = True

        p_tag = frame.paragraphs[0]
        p_tag.text = pillar["tag"]
        p_tag.font.name = FONT_TITLE
        p_tag.font.size = Pt(9.5)
        p_tag.font.bold = True
        p_tag.font.color.rgb = pillar["accent"]

        p_title = frame.add_paragraph()
        p_title.text = pillar["title"]
        p_title.font.name = FONT_TITLE
        p_title.font.size = Pt(12.5)
        p_title.font.bold = True
        p_title.font.color.rgb = COLOR_PRIMARY_TEXT
        p_title.space_before = Pt(3)
        p_title.space_after = Pt(8)

        for label, desc in pillar["items"]:
            p_item = frame.add_paragraph()
            p_item.text = f"•  {label}"
            p_item.font.name = FONT_BODY
            p_item.font.size = Pt(10)
            p_item.font.bold = True
            p_item.font.color.rgb = COLOR_PRIMARY_TEXT
            p_item.space_before = Pt(4)

            p_desc = frame.add_paragraph()
            p_desc.text = f"   {desc}"
            p_desc.font.name = FONT_BODY
            p_desc.font.size = Pt(9.5)
            p_desc.font.color.rgb = COLOR_SECONDARY_TEXT


# ---------------------------------------------------------------------------
# Slide 10: Results & Operational Metrics
# ---------------------------------------------------------------------------
def build_slide_10(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="Performance & Impact",
        slide_title="Results: Operational Metrics & Live Deliverables",
        slide_subtitle="Quantifiable performance benchmarks demonstrating speed, scalability, and analyst utility."
    )
    add_slide_footer(slide, 10)

    # 4 Highlight Metric Cards across the top
    metric_width = 2.7
    metric_height = 1.6
    top_metrics = [
        {"val": "60+", "label": "News Outlets Scraped", "sub": "Concurrent multi-region coverage"},
        {"val": "8", "label": "Parallel Chrome Workers", "sub": "Playwright CDP browser instances"},
        {"val": "20-40s", "label": "Incremental Run Time", "sub": "Fast delta updates via local LLM"},
        {"val": "100%", "label": "On-Premise Privacy", "sub": "Zero external cloud API leakage"}
    ]

    for idx, m in enumerate(top_metrics):
        left_pos = 0.8 + idx * (metric_width + 0.31)
        add_card_box(slide, left_pos, 2.0, metric_width, metric_height, fill_color=COLOR_CARD_HIGHLIGHT, border_color=COLOR_ACCENT_BLUE)

        box = slide.shapes.add_textbox(Inches(left_pos + 0.15), Inches(2.1), Inches(metric_width - 0.3), Inches(metric_height - 0.2))
        frame = box.text_frame
        frame.word_wrap = True

        p_val = frame.paragraphs[0]
        p_val.text = m["val"]
        p_val.font.name = FONT_TITLE
        p_val.font.size = Pt(26)
        p_val.font.bold = True
        p_val.font.color.rgb = COLOR_ACCENT_BLUE

        p_lbl = frame.add_paragraph()
        p_lbl.text = m["label"]
        p_lbl.font.name = FONT_TITLE
        p_lbl.font.size = Pt(10.5)
        p_lbl.font.bold = True
        p_lbl.font.color.rgb = COLOR_PRIMARY_TEXT

        p_sub = frame.add_paragraph()
        p_sub.text = m["sub"]
        p_sub.font.name = FONT_BODY
        p_sub.font.size = Pt(9.5)
        p_sub.font.color.rgb = COLOR_SECONDARY_TEXT

    # 2 Wide Deliverable Feature Cards at the bottom
    add_card_box(slide, 0.8, 3.85, 5.7, 2.9)
    box_left = slide.shapes.add_textbox(Inches(1.05), Inches(4.0), Inches(5.2), Inches(2.6))
    frame_left = box_left.text_frame
    frame_left.word_wrap = True

    p_del1_tag = frame_left.paragraphs[0]
    p_del1_tag.text = "OPERATIONAL DELIVERABLE 1"
    p_del1_tag.font.name = FONT_TITLE
    p_del1_tag.font.size = Pt(10)
    p_del1_tag.font.bold = True
    p_del1_tag.font.color.rgb = COLOR_ACCENT_TEAL

    p_del1_title = frame_left.add_paragraph()
    p_del1_title.text = "Real-Time Telemetry & Pipeline UI"
    p_del1_title.font.name = FONT_TITLE
    p_del1_title.font.size = Pt(14)
    p_del1_title.font.bold = True
    p_del1_title.font.color.rgb = COLOR_PRIMARY_TEXT
    p_del1_title.space_after = Pt(4)

    features_left = [
        "WebSocket broadcast provides second-by-second agent execution state.",
        "Interactive log viewer inspects real-time browser actions and DOM scraping.",
        "System settings portal for instant proxy switching and account recovery."
    ]
    for feat in features_left:
        p_feat = frame_left.add_paragraph()
        p_feat.text = f"• {feat}"
        p_feat.font.name = FONT_BODY
        p_feat.font.size = Pt(10.5)
        p_feat.font.color.rgb = COLOR_SECONDARY_TEXT
        p_feat.space_before = Pt(3)

    add_card_box(slide, 6.8, 3.85, 5.7, 2.9)
    box_right = slide.shapes.add_textbox(Inches(7.05), Inches(4.0), Inches(5.2), Inches(2.6))
    frame_right = box_right.text_frame
    frame_right.word_wrap = True

    p_del2_tag = frame_right.paragraphs[0]
    p_del2_tag.text = "OPERATIONAL DELIVERABLE 2"
    p_del2_tag.font.name = FONT_TITLE
    p_del2_tag.font.size = Pt(10)
    p_del2_tag.font.bold = True
    p_del2_tag.font.color.rgb = COLOR_ACCENT_BLUE

    p_del2_title = frame_right.add_paragraph()
    p_del2_title.text = "Analyst API & Multi-Source Filtering"
    p_del2_title.font.name = FONT_TITLE
    p_del2_title.font.size = Pt(14)
    p_del2_title.font.bold = True
    p_del2_title.font.color.rgb = COLOR_PRIMARY_TEXT
    p_del2_title.space_after = Pt(4)

    features_right = [
        "REST API endpoints with granular query parameters (?q=India&source=Dawn).",
        "Direct CSV download endpoints for automated analyst spreadsheet pipelines.",
        "Standardized boolean search syntax ready for LexisNexis, Google, and X."
    ]
    for feat in features_right:
        p_feat = frame_right.add_paragraph()
        p_feat.text = f"• {feat}"
        p_feat.font.name = FONT_BODY
        p_feat.font.size = Pt(10.5)
        p_feat.font.color.rgb = COLOR_SECONDARY_TEXT
        p_feat.space_before = Pt(3)


# ---------------------------------------------------------------------------
# Slide 11: Future Work, Conclusion & Questions
# ---------------------------------------------------------------------------
def build_slide_11(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="Looking Ahead",
        slide_title="Future Work, Conclusion & Open Discussion",
        slide_subtitle="Summary of achievements, upcoming roadmap items, and open discussion."
    )
    add_slide_footer(slide, 11)

    # Left Column: Future Work
    add_card_box(slide, 0.8, 2.0, 5.7, 4.75)
    left_box = slide.shapes.add_textbox(Inches(1.05), Inches(2.2), Inches(5.2), Inches(4.3))
    left_frame = left_box.text_frame
    left_frame.word_wrap = True

    p_tag1 = left_frame.paragraphs[0]
    p_tag1.text = "NEXT TECHNICAL MILESTONES"
    p_tag1.font.name = FONT_TITLE
    p_tag1.font.size = Pt(10)
    p_tag1.font.bold = True
    p_tag1.font.color.rgb = COLOR_ACCENT_BLUE

    p_title1 = left_frame.add_paragraph()
    p_title1.text = "Roadmap & Future Enhancements"
    p_title1.font.name = FONT_TITLE
    p_title1.font.size = Pt(15)
    p_title1.font.bold = True
    p_title1.font.color.rgb = COLOR_PRIMARY_TEXT
    p_title1.space_after = Pt(6)

    future_items = [
        ("Dense Multilingual Embeddings:", "Expanding beyond English with BGE-M3 dense vectors for deeper semantic clustering across international defense feeds."),
        ("Multi-Lingual Ingestion:", "Integrating local translation pipelines for Urdu, Arabic, and Hindi news sources before feeding clusters to the LLM."),
        ("Automated Intelligence Alerts:", "Configuring webhooks (Telegram, Slack, Email) when breaking event clusters exceed defined velocity thresholds.")
    ]

    for label, desc in future_items:
        p_item = left_frame.add_paragraph()
        p_item.text = f"→  {label}"
        p_item.font.name = FONT_BODY
        p_item.font.size = Pt(11)
        p_item.font.bold = True
        p_item.font.color.rgb = COLOR_PRIMARY_TEXT
        p_item.space_before = Pt(4)

        p_desc = left_frame.add_paragraph()
        p_desc.text = f"    {desc}"
        p_desc.font.name = FONT_BODY
        p_desc.font.size = Pt(10)
        p_desc.font.color.rgb = COLOR_SECONDARY_TEXT

    # Right Column: Conclusion & Questions Card
    add_card_box(slide, 6.8, 2.0, 5.7, 4.75, fill_color=COLOR_CARD_HIGHLIGHT, border_color=COLOR_ACCENT_BLUE)
    right_box = slide.shapes.add_textbox(Inches(7.1), Inches(2.3), Inches(5.1), Inches(4.1))
    right_frame = right_box.text_frame
    right_frame.word_wrap = True

    p_tag2 = right_frame.paragraphs[0]
    p_tag2.text = "WRAP-UP & SUMMARY"
    p_tag2.font.name = FONT_TITLE
    p_tag2.font.size = Pt(10)
    p_tag2.font.bold = True
    p_tag2.font.color.rgb = COLOR_ACCENT_BLUE

    p_title2 = right_frame.add_paragraph()
    p_title2.text = "Trendline Project Conclusion"
    p_title2.font.name = FONT_TITLE
    p_title2.font.size = Pt(15)
    p_title2.font.bold = True
    p_title2.font.color.rgb = COLOR_PRIMARY_TEXT
    p_title2.space_after = Pt(8)

    p_concl = right_frame.add_paragraph()
    p_concl.text = "Trendline demonstrates that cutting-edge OSINT intelligence does not require cloud SaaS dependencies. By pairing headless browser automation, statistical clustering, prompt injection defenses, and local private vision-language models, we deliver an autonomous, scalable, and completely private intelligence platform."
    p_concl.font.name = FONT_BODY
    p_concl.font.size = Pt(11)
    p_concl.font.color.rgb = COLOR_SECONDARY_TEXT
    p_concl.space_after = Pt(20)

    p_q_tag = right_frame.add_paragraph()
    p_q_tag.text = "OPEN FLOOR FOR DISCUSSION"
    p_q_tag.font.name = FONT_TITLE
    p_q_tag.font.size = Pt(10)
    p_q_tag.font.bold = True
    p_q_tag.font.color.rgb = COLOR_ACCENT_TEAL

    p_q = right_frame.add_paragraph()
    p_q.text = "Thank You! Questions?"
    p_q.font.name = FONT_TITLE
    p_q.font.size = Pt(24)
    p_q.font.bold = True
    p_q.font.color.rgb = COLOR_PRIMARY_TEXT
    p_q.space_before = Pt(4)

    p_contact = right_frame.add_paragraph()
    p_contact.text = "Hassan Mansoor  •  Lead Engineer  •  Trendline OSINT Project"
    p_contact.font.name = FONT_BODY
    p_contact.font.size = Pt(10.5)
    p_contact.font.color.rgb = COLOR_SECONDARY_TEXT


# ---------------------------------------------------------------------------
# Main Execution Function
# ---------------------------------------------------------------------------
def main():
    print("Initializing PowerPoint presentation...")
    presentation = Presentation()

    # Set 16:9 widescreen dimensions (13.333 inches x 7.5 inches)
    presentation.slide_width = Inches(13.333)
    presentation.slide_height = Inches(7.5)

    print("Building 11 presentation slides...")
    build_slide_1(presentation)   # Slide 1: Title
    build_slide_2(presentation)   # Slide 2: Agenda
    build_slide_3(presentation)   # Slide 3: Problem and Objectives
    build_slide_4(presentation)   # Slide 4: Project Overview
    build_slide_5(presentation)   # Slide 5: System Architecture
    build_slide_6(presentation)   # Slide 6: Technology Stack & Rationale
    build_slide_7(presentation)   # Slide 7: Methodology & Pipeline Flow
    build_slide_8(presentation)   # Slide 8: Challenges & Solutions
    build_slide_9(presentation)   # Slide 9: Security Architecture & Defensive Safeguards
    build_slide_10(presentation)  # Slide 10: Results & Performance Metrics
    build_slide_11(presentation)  # Slide 11: Future Work, Conclusion & Questions

    output_path = os.path.abspath("Trendline_Presentation.pptx")
    try:
        print(f"Saving presentation to: {output_path}")
        presentation.save(output_path)
        print("Presentation created successfully!")
    except PermissionError:
        alternative_path = os.path.abspath("Trendline_Presentation_v2.pptx")
        print(f"Notice: {output_path} is currently open in PowerPoint (file locked).")
        print(f"Saving updated presentation to: {alternative_path}")
        presentation.save(alternative_path)
        print(f"Presentation saved successfully to: {alternative_path}")


if __name__ == "__main__":
    main()
