"""
create_layman_presentation.py

Generates a simple, elegant, high-level 5-slide PowerPoint presentation
explaining the Trendline Social Media OSINT Platform for a non-technical, layman audience.

Strict Guidelines Followed:
- No CS jargon (no mention of JSON, LLM, DOM, HTML, PCA, Medoid, Cosine, CDP, browser agents, etc.)
- Employs natural, accessible terminology: news fetching, news scraping, twitter scraping,
  defence military news, govt affairs, politics, Social Media OSINT Platform.
- 5 clean, beautifully spaced slides with modern minimalist styling.
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE


# ---------------------------------------------------------------------------
# Visual Style Palette (Minimalist, Executive, High Readability)
# ---------------------------------------------------------------------------
COLOR_BACKGROUND = RGBColor(248, 250, 252)       # Light slate tint
COLOR_CARD_BACKGROUND = RGBColor(255, 255, 255)  # Clean pure white card
COLOR_CARD_BORDER = RGBColor(226, 232, 240)      # Subtle border
COLOR_CARD_HIGHLIGHT = RGBColor(239, 246, 255)   # Light blue tint

COLOR_PRIMARY_TEXT = RGBColor(15, 23, 42)        # Slate 900 for main titles
COLOR_SECONDARY_TEXT = RGBColor(71, 85, 105)     # Slate 600 for body descriptions
COLOR_MUTED_TEXT = RGBColor(148, 163, 184)       # Slate 400 for footer metadata

COLOR_ACCENT_BLUE = RGBColor(37, 99, 235)        # Brand blue
COLOR_ACCENT_TEAL = RGBColor(13, 148, 136)       # Teal for outcomes
COLOR_ACCENT_NAVY = RGBColor(30, 58, 138)        # Navy blue

FONT_HEADING = "Segoe UI"
FONT_BODY = "Segoe UI"
TOTAL_SLIDES = 5


def create_blank_slide(presentation):
    """
    Creates a slide with a clean minimalist background.
    """
    blank_layout = presentation.slide_layouts[6]
    slide = presentation.slides.add_slide(blank_layout)

    bg_rect = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(0),
        Inches(0),
        presentation.slide_width,
        presentation.slide_height
    )
    bg_rect.fill.solid()
    bg_rect.fill.fore_color.rgb = COLOR_BACKGROUND
    bg_rect.line.fill.background()

    return slide


def add_slide_header(slide, category_tag, slide_title, slide_subtitle):
    """
    Adds a clean, standard title header across content slides.
    """
    tag_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.5), Inches(9.0), Inches(0.35))
    tag_frame = tag_box.text_frame
    tag_frame.word_wrap = True
    tag_p = tag_frame.paragraphs[0]
    tag_p.text = category_tag.upper()
    tag_p.font.name = FONT_HEADING
    tag_p.font.size = Pt(11)
    tag_p.font.bold = True
    tag_p.font.color.rgb = COLOR_ACCENT_BLUE

    title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.85), Inches(11.5), Inches(0.6))
    title_frame = title_box.text_frame
    title_frame.word_wrap = True
    title_p = title_frame.paragraphs[0]
    title_p.text = slide_title
    title_p.font.name = FONT_HEADING
    title_p.font.size = Pt(24)
    title_p.font.bold = True
    title_p.font.color.rgb = COLOR_PRIMARY_TEXT

    sub_box = slide.shapes.add_textbox(Inches(0.8), Inches(1.5), Inches(11.5), Inches(0.45))
    sub_frame = sub_box.text_frame
    sub_frame.word_wrap = True
    sub_p = sub_frame.paragraphs[0]
    sub_p.text = slide_subtitle
    sub_p.font.name = FONT_BODY
    sub_p.font.size = Pt(13)
    sub_p.font.color.rgb = COLOR_SECONDARY_TEXT


def add_slide_footer(slide, current_slide_number):
    """
    Subtle footer with presenter name and slide number.
    """
    footer_box = slide.shapes.add_textbox(Inches(0.8), Inches(7.0), Inches(11.733), Inches(0.35))
    footer_frame = footer_box.text_frame
    footer_p = footer_frame.paragraphs[0]
    footer_p.text = f"Trendline — Social Media OSINT Platform   |   Hassan Mansoor   |   October 2026   |   Slide {current_slide_number} of {TOTAL_SLIDES}"
    footer_p.font.name = FONT_BODY
    footer_p.font.size = Pt(9)
    footer_p.font.color.rgb = COLOR_MUTED_TEXT


def add_card_box(slide, left_inch, top_inch, width_inch, height_inch, fill_color=COLOR_CARD_BACKGROUND, border_color=COLOR_CARD_BORDER):
    """
    Draws a minimalist rounded card container.
    """
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left_inch),
        Inches(top_inch),
        Inches(width_inch),
        Inches(height_inch)
    )
    card.fill.solid()
    card.fill.fore_color.rgb = fill_color
    card.line.color.rgb = border_color
    card.line.width = Pt(1)
    return card


# ---------------------------------------------------------------------------
# Slide 1: Title Slide (High-Level Introduction)
# ---------------------------------------------------------------------------
def build_slide_1(presentation):
    slide = create_blank_slide(presentation)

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

    tag_box = slide.shapes.add_textbox(Inches(0.8), Inches(2.05), Inches(8.0), Inches(0.4))
    tag_p = tag_box.text_frame.paragraphs[0]
    tag_p.text = "SOCIAL MEDIA OSINT PLATFORM"
    tag_p.font.name = FONT_HEADING
    tag_p.font.size = Pt(12)
    tag_p.font.bold = True
    tag_p.font.color.rgb = COLOR_ACCENT_BLUE

    title_box = slide.shapes.add_textbox(Inches(0.8), Inches(2.4), Inches(11.5), Inches(1.2))
    title_p = title_box.text_frame.paragraphs[0]
    title_p.text = "Trendline"
    title_p.font.name = FONT_HEADING
    title_p.font.size = Pt(56)
    title_p.font.bold = True
    title_p.font.color.rgb = COLOR_PRIMARY_TEXT

    sub_box = slide.shapes.add_textbox(Inches(0.8), Inches(3.75), Inches(10.5), Inches(1.1))
    sub_frame = sub_box.text_frame
    sub_frame.word_wrap = True
    sub_p = sub_frame.paragraphs[0]
    sub_p.text = "Autonomous Intelligence Gathering: Turning the Flood of Daily News and Social Media Noise into Clear, Actionable Briefings."
    sub_p.font.name = FONT_BODY
    sub_p.font.size = Pt(18)
    sub_p.font.color.rgb = COLOR_SECONDARY_TEXT

    # Presenter card
    add_card_box(slide, 0.8, 5.2, 5.5, 1.4)
    meta_box = slide.shapes.add_textbox(Inches(1.0), Inches(5.35), Inches(5.1), Inches(1.1))
    meta_frame = meta_box.text_frame
    p1 = meta_frame.paragraphs[0]
    p1.text = "Presenter:"
    p1.font.name = FONT_BODY
    p1.font.size = Pt(11)
    p1.font.color.rgb = COLOR_MUTED_TEXT

    p2 = meta_frame.add_paragraph()
    p2.text = "Hassan Mansoor"
    p2.font.name = FONT_HEADING
    p2.font.size = Pt(16)
    p2.font.bold = True
    p2.font.color.rgb = COLOR_PRIMARY_TEXT

    p3 = meta_frame.add_paragraph()
    p3.text = "Project Lead   |   Executive Presentation   |   October 2026"
    p3.font.name = FONT_BODY
    p3.font.size = Pt(11)
    p3.font.color.rgb = COLOR_SECONDARY_TEXT

    # Quick abstract callout on the right
    add_card_box(slide, 6.7, 5.2, 5.8, 1.4, fill_color=COLOR_CARD_HIGHLIGHT, border_color=COLOR_ACCENT_BLUE)
    pill_box = slide.shapes.add_textbox(Inches(6.9), Inches(5.4), Inches(5.4), Inches(1.0))
    pill_frame = pill_box.text_frame
    pill_frame.word_wrap = True
    pp1 = pill_frame.paragraphs[0]
    pp1.text = "Top-Level Overview"
    pp1.font.name = FONT_HEADING
    pp1.font.size = Pt(11)
    pp1.font.bold = True
    pp1.font.color.rgb = COLOR_ACCENT_BLUE

    pp2 = pill_frame.add_paragraph()
    pp2.text = "An automated platform that continuously watches global newspapers and Twitter, filters out gossip, groups similar stories, and delivers clean briefings."
    pp2.font.name = FONT_BODY
    pp2.font.size = Pt(11)
    pp2.font.color.rgb = COLOR_PRIMARY_TEXT


# ---------------------------------------------------------------------------
# Slide 2: The Challenge & The Vision (Why It Matters)
# ---------------------------------------------------------------------------
def build_slide_2(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="The Need & Motivation",
        slide_title="The Information Challenge: Drowning in Noise",
        slide_subtitle="Why modern intelligence analysts, journalists, and decision-makers need an autonomous monitoring platform."
    )
    add_slide_footer(slide, 2)

    card_width = 5.7
    card_height = 4.6

    # Left: The Challenge
    add_card_box(slide, 0.8, 2.1, card_width, card_height)
    box_left = slide.shapes.add_textbox(Inches(1.1), Inches(2.3), Inches(5.1), Inches(4.2))
    f_left = box_left.text_frame
    f_left.word_wrap = True

    p_tag1 = f_left.paragraphs[0]
    p_tag1.text = "THE PROBLEM TODAY"
    p_tag1.font.name = FONT_HEADING
    p_tag1.font.size = Pt(11)
    p_tag1.font.bold = True
    p_tag1.font.color.rgb = RGBColor(220, 38, 38)

    p_title1 = f_left.add_paragraph()
    p_title1.text = "Information Overload & Fragmented News"
    p_title1.font.name = FONT_HEADING
    p_title1.font.size = Pt(16)
    p_title1.font.bold = True
    p_title1.font.color.rgb = COLOR_PRIMARY_TEXT
    p_title1.space_after = Pt(8)

    items_left = [
        ("Too Many Scattered Outlets:", "Crucial developments are spread across dozens of regional newspapers, defense portals, and television feeds. No human can check every outlet every hour."),
        ("Fast-Moving Social Media:", "Breaking scoops often appear first on Twitter hours before formal newsrooms publish them, but they are mixed in with millions of unrelated posts."),
        ("Endless Duplicates & Fluff:", "Ten different newspapers report the exact same event with slightly different wording, burying genuinely important strategic news beneath repetitive clutter.")
    ]

    for label, desc in items_left:
        p_item = f_left.add_paragraph()
        p_item.text = f"•  {label}"
        p_item.font.name = FONT_BODY
        p_item.font.size = Pt(11)
        p_item.font.bold = True
        p_item.font.color.rgb = COLOR_PRIMARY_TEXT
        p_item.space_before = Pt(6)

        p_desc = f_left.add_paragraph()
        p_desc.text = f"    {desc}"
        p_desc.font.name = FONT_BODY
        p_desc.font.size = Pt(10.5)
        p_desc.font.color.rgb = COLOR_SECONDARY_TEXT

    # Right: The Trendline Vision
    add_card_box(slide, 6.8, 2.1, card_width, card_height, fill_color=COLOR_CARD_HIGHLIGHT, border_color=COLOR_ACCENT_BLUE)
    box_right = slide.shapes.add_textbox(Inches(7.1), Inches(2.3), Inches(5.1), Inches(4.2))
    f_right = box_right.text_frame
    f_right.word_wrap = True

    p_tag2 = f_right.paragraphs[0]
    p_tag2.text = "THE TRENDLINE SOLUTION"
    p_tag2.font.name = FONT_HEADING
    p_tag2.font.size = Pt(11)
    p_tag2.font.bold = True
    p_tag2.font.color.rgb = COLOR_ACCENT_TEAL

    p_title2 = f_right.add_paragraph()
    p_title2.text = "A Smart 24/7 Intelligence Watchdog"
    p_title2.font.name = FONT_HEADING
    p_title2.font.size = Pt(16)
    p_title2.font.bold = True
    p_title2.font.color.rgb = COLOR_PRIMARY_TEXT
    p_title2.space_after = Pt(8)

    items_right = [
        ("Automated Continuous Monitoring:", "Trendline constantly surveys dozens of news portals and verified social channels around the clock, so breaking developments are never missed."),
        ("Intelligent Story Grouping:", "It automatically recognizes when competing newsrooms are talking about the exact same story and groups them into one clean, verified topic."),
        ("Instant Executive Briefings:", "It cuts out clickbait and presents decision-makers with crisp, reliable summaries and ready-to-use search keywords for instant research.")
    ]

    for label, desc in items_right:
        p_item = f_right.add_paragraph()
        p_item.text = f"✓  {label}"
        p_item.font.name = FONT_BODY
        p_item.font.size = Pt(11)
        p_item.font.bold = True
        p_item.font.color.rgb = COLOR_PRIMARY_TEXT
        p_item.space_before = Pt(6)

        p_desc = f_right.add_paragraph()
        p_desc.text = f"    {desc}"
        p_desc.font.name = FONT_BODY
        p_desc.font.size = Pt(10.5)
        p_desc.font.color.rgb = COLOR_SECONDARY_TEXT


# ---------------------------------------------------------------------------
# Slide 3: The 3-Step Pipeline (How It Works Simply)
# ---------------------------------------------------------------------------
def build_slide_3(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="The Process",
        slide_title="How It Works: From Raw Headlines to Clear Briefings",
        slide_subtitle="A simple three-stage journey that turns scattered internet chatter into structured intelligence."
    )
    add_slide_footer(slide, 3)

    steps = [
        {
            "num": "STEP 01",
            "title": "News Fetching & Twitter Scraping",
            "tag": "COLLECTION",
            "accent": COLOR_ACCENT_BLUE,
            "desc": "The platform continuously sweeps through major newspapers and key social media feeds.\n\n• Sweeps dozens of national and international news sites simultaneously.\n• Performs focused twitter scraping on verified defense and diplomatic accounts.\n• Harvests breaking developments in real time without human intervention."
        },
        {
            "num": "STEP 02",
            "title": "Smart Cleaning & Story Grouping",
            "tag": "FILTERING",
            "accent": COLOR_ACCENT_NAVY,
            "desc": "Raw information is noisy. The platform cleans the data and connects the dots across outlets.\n\n• Discards clickbait, advertisements, entertainment, and gossip.\n• Understands story context so Quetta and Karachi events never get mixed up.\n• Combines duplicate reports from rival newspapers into one single verified event."
        },
        {
            "num": "STEP 03",
            "title": "Briefing Generation & Smart Search",
            "tag": "SYNTHESIS",
            "accent": COLOR_ACCENT_TEAL,
            "desc": "The system prepares ready-to-read executive briefings for analysts and decision-makers.\n\n• Writes a clear, balanced headline summarizing the event.\n• Formulates high-precision search keywords ready to copy or search.\n• Links every story directly back to its original newsroom articles for verification."
        }
    ]

    card_width = 3.65
    card_height = 4.6
    left_positions = [0.8, 4.84, 8.88]

    for idx, st in enumerate(steps):
        left_pos = left_positions[idx]
        add_card_box(slide, left_pos, 2.1, card_width, card_height)

        box = slide.shapes.add_textbox(Inches(left_pos + 0.25), Inches(2.3), Inches(card_width - 0.5), Inches(card_height - 0.4))
        frame = box.text_frame
        frame.word_wrap = True

        p_num = frame.paragraphs[0]
        p_num.text = st["num"]
        p_num.font.name = FONT_HEADING
        p_num.font.size = Pt(11)
        p_num.font.bold = True
        p_num.font.color.rgb = st["accent"]

        p_title = frame.add_paragraph()
        p_title.text = st["title"]
        p_title.font.name = FONT_HEADING
        p_title.font.size = Pt(14)
        p_title.font.bold = True
        p_title.font.color.rgb = COLOR_PRIMARY_TEXT
        p_title.space_before = Pt(4)
        p_title.space_after = Pt(10)

        p_desc = frame.add_paragraph()
        p_desc.text = st["desc"]
        p_desc.font.name = FONT_BODY
        p_desc.font.size = Pt(11)
        p_desc.font.color.rgb = COLOR_SECONDARY_TEXT


# ---------------------------------------------------------------------------
# Slide 4: Key Pillars of Focus & Content Coverage
# ---------------------------------------------------------------------------
def build_slide_4(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="Coverage Scope",
        slide_title="What Does Trendline Track? Four Core Pillars",
        slide_subtitle="Focused intelligence monitoring tailored specifically for high-impact national and global affairs."
    )
    add_slide_footer(slide, 4)

    pillars = [
        {
            "tag": "PILLAR 1",
            "title": "Defence & Military News",
            "desc": "Tracking armed forces announcements, strategic weapons tests, border and security operations, defense agreements, and aerospace procurements."
        },
        {
            "tag": "PILLAR 2",
            "title": "Government Affairs & Politics",
            "desc": "Monitoring key parliamentary decisions, national economic policies, cabinet updates, high-court legal rulings, and leadership statements."
        },
        {
            "tag": "PILLAR 3",
            "title": "International Diplomacy & Treaties",
            "desc": "Tracking bilateral state summits, regional trade negotiations, foreign policy declarations, and geopolitical developments across neighboring states."
        },
        {
            "tag": "PILLAR 4",
            "title": "Social Media Ground Scoops",
            "desc": "Capturing real-time field reports, breaking social media buzz, and expert commentary from verified journalists before it hits broadcast media."
        }
    ]

    card_width = 5.7
    card_height = 2.15
    coords = [
        (0.8, 2.1),
        (6.8, 2.1),
        (0.8, 4.55),
        (6.8, 4.55)
    ]

    for idx, p in enumerate(pillars):
        left_pos, top_pos = coords[idx]
        add_card_box(slide, left_pos, top_pos, card_width, card_height)

        box = slide.shapes.add_textbox(Inches(left_pos + 0.3), Inches(top_pos + 0.2), Inches(card_width - 0.6), Inches(card_height - 0.4))
        frame = box.text_frame
        frame.word_wrap = True

        p_tag = frame.paragraphs[0]
        p_tag.text = p["tag"]
        p_tag.font.name = FONT_HEADING
        p_tag.font.size = Pt(10)
        p_tag.font.bold = True
        p_tag.font.color.rgb = COLOR_ACCENT_BLUE

        p_title = frame.add_paragraph()
        p_title.text = p["title"]
        p_title.font.name = FONT_HEADING
        p_title.font.size = Pt(14)
        p_title.font.bold = True
        p_title.font.color.rgb = COLOR_PRIMARY_TEXT
        p_title.space_after = Pt(4)

        p_desc = frame.add_paragraph()
        p_desc.text = p["desc"]
        p_desc.font.name = FONT_BODY
        p_desc.font.size = Pt(11)
        p_desc.font.color.rgb = COLOR_SECONDARY_TEXT


# ---------------------------------------------------------------------------
# Slide 5: The Value Delivered & Outcome (Conclusion & Q&A)
# ---------------------------------------------------------------------------
def build_slide_5(presentation):
    slide = create_blank_slide(presentation)
    add_slide_header(
        slide,
        category_tag="The Outcome",
        slide_title="The Value Delivered: Clarity, Speed & Privacy",
        slide_subtitle="Empowering research teams, newsrooms, and analysts with faster, safer intelligence."
    )
    add_slide_footer(slide, 5)

    card_width = 5.7
    card_height = 4.6

    # Left: 4 Big Benefits
    add_card_box(slide, 0.8, 2.1, card_width, card_height)
    box_left = slide.shapes.add_textbox(Inches(1.1), Inches(2.3), Inches(5.1), Inches(4.2))
    f_left = box_left.text_frame
    f_left.word_wrap = True

    p_tag1 = f_left.paragraphs[0]
    p_tag1.text = "CORE ADVANTAGES"
    p_tag1.font.name = FONT_HEADING
    p_tag1.font.size = Pt(11)
    p_tag1.font.bold = True
    p_tag1.font.color.rgb = COLOR_ACCENT_TEAL

    p_title1 = f_left.add_paragraph()
    p_title1.text = "Why Trendline Transforms Research"
    p_title1.font.name = FONT_HEADING
    p_title1.font.size = Pt(16)
    p_title1.font.bold = True
    p_title1.font.color.rgb = COLOR_PRIMARY_TEXT
    p_title1.space_after = Pt(8)

    benefits = [
        ("Hours of Reading in Seconds:", "Automates the tedious task of browsing 80+ news sites, summarizing the entire news landscape in moments."),
        ("100% In-House & Private:", "The platform runs completely on local private systems—no sensitive queries or reading habits are ever shared with third-party cloud services."),
        ("One-Click Report Exports:", "Filter by news source or topic keyword, and instantly download clean spreadsheets and reports for meetings or articles."),
        ("24/7 Autonomous Watch:", "Operates continuously day and night, so you start every morning with a curated briefing of everything that happened.")
    ]

    for label, desc in benefits:
        p_item = f_left.add_paragraph()
        p_item.text = f"★  {label}"
        p_item.font.name = FONT_BODY
        p_item.font.size = Pt(11)
        p_item.font.bold = True
        p_item.font.color.rgb = COLOR_PRIMARY_TEXT
        p_item.space_before = Pt(4)

        p_desc = f_left.add_paragraph()
        p_desc.text = f"    {desc}"
        p_desc.font.name = FONT_BODY
        p_desc.font.size = Pt(10)
        p_desc.font.color.rgb = COLOR_SECONDARY_TEXT

    # Right: Summary Wrap-Up & Q&A
    add_card_box(slide, 6.8, 2.1, card_width, card_height, fill_color=COLOR_CARD_HIGHLIGHT, border_color=COLOR_ACCENT_BLUE)
    box_right = slide.shapes.add_textbox(Inches(7.1), Inches(2.4), Inches(5.1), Inches(4.0))
    f_right = box_right.text_frame
    f_right.word_wrap = True

    p_tag2 = f_right.paragraphs[0]
    p_tag2.text = "EXECUTIVE SUMMARY"
    p_tag2.font.name = FONT_HEADING
    p_tag2.font.size = Pt(11)
    p_tag2.font.bold = True
    p_tag2.font.color.rgb = COLOR_ACCENT_BLUE

    p_title2 = f_right.add_paragraph()
    p_title2.text = "Turning Noise Into Knowledge"
    p_title2.font.name = FONT_HEADING
    p_title2.font.size = Pt(16)
    p_title2.font.bold = True
    p_title2.font.color.rgb = COLOR_PRIMARY_TEXT
    p_title2.space_after = Pt(8)

    p_summary = f_right.add_paragraph()
    p_summary.text = "In an era of relentless internet clutter, Trendline acts as a tireless digital sentinel—fetching the news, scraping verified social channels, eliminating duplicates, and presenting clean, unbiased intelligence on defence, government affairs, and geopolitics."
    p_summary.font.name = FONT_BODY
    p_summary.font.size = Pt(11.5)
    p_summary.font.color.rgb = COLOR_SECONDARY_TEXT
    p_summary.space_after = Pt(24)

    p_q_tag = f_right.add_paragraph()
    p_q_tag.text = "OPEN DISCUSSION"
    p_q_tag.font.name = FONT_HEADING
    p_q_tag.font.size = Pt(10)
    p_q_tag.font.bold = True
    p_q_tag.font.color.rgb = COLOR_ACCENT_TEAL

    p_q = f_right.add_paragraph()
    p_q.text = "Thank You! Questions?"
    p_q.font.name = FONT_HEADING
    p_q.font.size = Pt(26)
    p_q.font.bold = True
    p_q.font.color.rgb = COLOR_PRIMARY_TEXT
    p_q.space_before = Pt(2)

    p_contact = f_right.add_paragraph()
    p_contact.text = "Hassan Mansoor  •  Lead Project Engineer"
    p_contact.font.name = FONT_BODY
    p_contact.font.size = Pt(11)
    p_contact.font.color.rgb = COLOR_SECONDARY_TEXT


# ---------------------------------------------------------------------------
# Main Execution Function
# ---------------------------------------------------------------------------
def main():
    print("Initializing Layman Presentation...")
    presentation = Presentation()

    presentation.slide_width = Inches(13.333)
    presentation.slide_height = Inches(7.5)

    print("Building 5 high-level slides...")
    build_slide_1(presentation)  # Slide 1: Title
    build_slide_2(presentation)  # Slide 2: The Challenge & Vision
    build_slide_3(presentation)  # Slide 3: How It Works (3-Step Pipeline)
    build_slide_4(presentation)  # Slide 4: 4 Core Pillars of Coverage
    build_slide_5(presentation)  # Slide 5: Value Delivered & Q&A

    output_path = os.path.abspath("Trendline_Layman_Presentation.pptx")
    print(f"Saving presentation to: {output_path}")
    presentation.save(output_path)
    print("Presentation created successfully!")


if __name__ == "__main__":
    main()
