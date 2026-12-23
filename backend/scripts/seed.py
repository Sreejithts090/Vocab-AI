from __future__ import annotations

import argparse
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

from sqlalchemy import func, select

# Allow running directly as `python scripts/seed.py` from `backend/`
_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.core.database import SessionLocal  # noqa: E402
from app.models.vocab import Word  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

SAMPLE_WORDS: list[dict] = [
    {
        "word": "Pragmatic",
        "pronunciation": "prag-MAT-ik",
        "part_of_speech": "adjective",
        "definition": "Dealing with problems sensibly and realistically based on practical considerations rather than rigid theory.",
        "synonyms": ["practical", "realistic", "sensible", "results-oriented"],
        "antonyms": ["idealistic", "impractical", "dogmatic"],
        "interview_example": "Rather than rewriting the entire monolith, I took a pragmatic approach and extracted the highest-latency billing service first.",
        "exam_example": "The committee favored a pragmatic fiscal reform over sweeping ideological proposals that lacked legislative support.",
        "daily_life_example": "Packing one versatile jacket for the trip was a pragmatic choice given the unpredictable weather.",
        "difficulty": "Intermediate",
    },
    {
        "word": "Articulate",
        "pronunciation": "ahr-TIK-yoo-lit",
        "part_of_speech": "adjective",
        "definition": "Having or showing the ability to speak fluently, coherently, and persuasively.",
        "synonyms": ["eloquent", "lucid", "coherent", "expressive"],
        "antonyms": ["inarticulate", "halting", "unclear"],
        "interview_example": "Her articulate breakdown of system trade-offs immediately gave the hiring panel confidence in her leadership readiness.",
        "exam_example": "In persuasive essays, an articulate thesis guides the reader through each supporting argument effortlessly.",
        "daily_life_example": "He was remarkably articulate when explaining the insurance claim options to his parents.",
        "difficulty": "Intermediate",
    },
    {
        "word": "Mitigate",
        "pronunciation": "MIT-ih-gayt",
        "part_of_speech": "verb",
        "definition": "To make something less severe, serious, risky, or painful.",
        "synonyms": ["alleviate", "reduce", "lessen", "temper"],
        "antonyms": ["aggravate", "exacerbate", "intensify"],
        "interview_example": "We introduced canary deployments and automated rollbacks to mitigate the risk of production outages.",
        "exam_example": "Wetland restoration can significantly mitigate coastal flooding during extreme monsoon events.",
        "daily_life_example": "Setting calendar reminders helped mitigate the stress of juggling multiple deadlines.",
        "difficulty": "Intermediate",
    },
    {
        "word": "Laconic",
        "pronunciation": "luh-KON-ik",
        "part_of_speech": "adjective",
        "definition": "Using very few words; concisely pithy to the point of seeming blunt or terse.",
        "synonyms": ["concise", "terse", "succinct", "pithy"],
        "antonyms": ["verbose", "loquacious", "wordy"],
        "interview_example": "When asked about the outage, the SRE delivered a laconic summary covering root cause, impact, and prevention in three sentences.",
        "exam_example": "Unlike her rambling predecessor, the new senator was known for laconic rebuttals that resonated with voters.",
        "daily_life_example": "My brother's laconic reply to my five-paragraph travel update was simply: 'Sounds fun.'",
        "difficulty": "Advanced",
    },
    {
        "word": "Ubiquitous",
        "pronunciation": "yoo-BIK-wih-tus",
        "part_of_speech": "adjective",
        "definition": "Present, appearing, or found everywhere at the same time.",
        "synonyms": ["omnipresent", "pervasive", "universal", "widespread"],
        "antonyms": ["rare", "scarce", "isolated"],
        "interview_example": "Because observability dashboards are now ubiquitous across our microservices, incident triage takes minutes instead of hours.",
        "exam_example": "Digital payment QR codes have become ubiquitous even in remote rural markets across the country.",
        "daily_life_example": "Noise-canceling earbuds seem ubiquitous on the morning subway commute.",
        "difficulty": "Advanced",
    },
    {
        "word": "Alacrity",
        "pronunciation": "uh-LAK-rih-tee",
        "part_of_speech": "noun",
        "definition": "Brisk and cheerful readiness; eager willingness to act.",
        "synonyms": ["eagerness", "promptness", "willingness", "enthusiasm"],
        "antonyms": ["reluctance", "apathy", "hesitation"],
        "interview_example": "She accepted the cross-functional migration project with alacrity and delivered the design doc two days early.",
        "exam_example": "The interns responded with alacrity when invited to present their policy brief to the review board.",
        "daily_life_example": "When I mentioned trying the new bakery down the street, everyone agreed with alacrity.",
        "difficulty": "Advanced",
    },
    {
        "word": "Corroborate",
        "pronunciation": "kuh-ROB-uh-rayt",
        "part_of_speech": "verb",
        "definition": "To confirm or give support to a statement, theory, or finding with additional evidence.",
        "synonyms": ["confirm", "validate", "substantiate", "verify"],
        "antonyms": ["refute", "contradict", "disprove"],
        "interview_example": "I ran A/B telemetry logs to corroborate the hypothesis that onboarding friction drove early churn.",
        "exam_example": "Two independent archaeological surveys corroborate the manuscript's description of the ancient trade route.",
        "daily_life_example": "My receipt helped corroborate my claim that the subscription had already been canceled.",
        "difficulty": "Advanced",
    },
    {
        "word": "Ambiguous",
        "pronunciation": "am-BIG-yoo-us",
        "part_of_speech": "adjective",
        "definition": "Open to more than one interpretation; not having a single clear meaning.",
        "synonyms": ["unclear", "vague", "equivocal", "cryptic"],
        "antonyms": ["explicit", "unambiguous", "clear"],
        "interview_example": "Before coding, I clarified ambiguous acceptance criteria with the product manager to avoid costly rework.",
        "exam_example": "Legal drafts avoid ambiguous phrasing because courts strictly scrutinize competing interpretations.",
        "daily_life_example": "The landlord's ambiguous text left us unsure whether repairs would start Tuesday or Thursday.",
        "difficulty": "Intermediate",
    },
    {
        "word": "Fastidious",
        "pronunciation": "fas-TID-ee-us",
        "part_of_speech": "adjective",
        "definition": "Very attentive to and concerned about accuracy, precision, and small details.",
        "synonyms": ["meticulous", "scrupulous", "exacting", "thorough"],
        "antonyms": ["careless", "slipshod", "lax"],
        "interview_example": "As a security engineer, I am fastidious about validating authorization checks on every state-changing endpoint.",
        "exam_example": "The editor's fastidious fact-checking caught three subtle chronological discrepancies before publication.",
        "daily_life_example": "My coffee-loving roommate is fastidious about weighing every gram of beans before brewing.",
        "difficulty": "Advanced",
    },
    {
        "word": "Equanimity",
        "pronunciation": "ee-kwuh-NIM-ih-tee",
        "part_of_speech": "noun",
        "definition": "Mental calmness, composure, and evenness of temper, especially under pressure.",
        "synonyms": ["composure", "serenity", "poise", "calmness"],
        "antonyms": ["agitation", "panic", "anxiety"],
        "interview_example": "When a live demo failed during the stakeholder review, he handled the glitch with equanimity and pivoted smoothly to recorded metrics.",
        "exam_example": "Diplomatic negotiators must retain equanimity even when discussions grow contentious.",
        "daily_life_example": "She listened to the delayed-flight announcement with impressive equanimity and quickly rebooked online.",
        "difficulty": "Advanced",
    },
    {
        "word": "Cogent",
        "pronunciation": "KOH-junt",
        "part_of_speech": "adjective",
        "definition": "Clear, logical, and convincingly reasoned.",
        "synonyms": ["compelling", "persuasive", "lucid", "well-reasoned"],
        "antonyms": ["unconvincing", "weak", "illogical"],
        "interview_example": "Present a cogent argument comparing SQL and NoSQL consistency guarantees before selecting a datastore.",
        "exam_example": "Top-scoring analytical writing responses balance cogent evidence with concise transitions.",
        "daily_life_example": "After a cogent explanation of total ownership costs, we opted for the hybrid sedan.",
        "difficulty": "Advanced",
    },
    {
        "word": "Ephemeral",
        "pronunciation": "ih-FEM-er-ul",
        "part_of_speech": "adjective",
        "definition": "Lasting for a very short time; fleeting and transitory.",
        "synonyms": ["fleeting", "transient", "brief", "short-lived"],
        "antonyms": ["permanent", "enduring", "lasting"],
        "interview_example": "We store short-lived session state in ephemeral containers so scaling horizontally stays stateless and reliable.",
        "exam_example": "Critics dismissed the viral trend as ephemeral rather than a lasting cultural shift.",
        "daily_life_example": "The golden sunset over the hills was breathtakingly ephemeral, fading within ten minutes.",
        "difficulty": "Advanced",
    },
]


def seed_words() -> int:
    """Insert sample vocabulary words idempotently with sequential featured dates ending today."""
    today = date.today()
    total = len(SAMPLE_WORDS)
    inserted = 0

    with SessionLocal() as db:
        for index, entry in enumerate(SAMPLE_WORDS):
            featured_date = today - timedelta(days=(total - 1 - index))
            existing_word = db.execute(
                select(Word).where(func.lower(Word.word) == entry["word"].lower())
            ).scalar_one_or_none()
            if existing_word is not None:
                continue

            date_taken = db.execute(
                select(Word.id).where(Word.featured_date == featured_date)
            ).scalar_one_or_none()

            word = Word(
                word=entry["word"],
                pronunciation=entry["pronunciation"],
                part_of_speech=entry["part_of_speech"],
                definition=entry["definition"],
                synonyms=entry["synonyms"],
                antonyms=entry["antonyms"],
                interview_example=entry["interview_example"],
                exam_example=entry["exam_example"],
                daily_life_example=entry["daily_life_example"],
                difficulty=entry["difficulty"],
                source_name="Vocab AI Seed",
                source_url="",
                featured_date=None if date_taken is not None else featured_date,
            )
            db.add(word)
            inserted += 1

        db.commit()

    logger.info("Seed complete: inserted %d new word(s) (%d total curated).", inserted, total)
    return inserted


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Vocab AI sample vocabulary words.")
    parser.add_argument(
        "--ingest-rag",
        action="store_true",
        help="Also embed FAQ docs and vocabulary words into pgvector after seeding.",
    )
    args = parser.parse_args()

    seed_words()

    if args.ingest_rag:
        from app.rag.ingest import ingest_all

        stats = ingest_all()
        logger.info("RAG ingestion stats: %s", stats)


if __name__ == "__main__":
    main()
