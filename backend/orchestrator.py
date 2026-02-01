import os
import re
import json
import base64
import asyncio
import logging
from typing import Dict, Any
import httpx
from openai import AsyncOpenAI
from elevenlabs.client import ElevenLabs

# Initialize logging
logger = logging.getLogger(__name__)

# --- Configuration Constants ---
ELEVENLABS_VOICE_ID = "JBFqnCBsd6RMkjVDRZzb"
ELEVENLABS_MODEL_ID = "eleven_multilingual_v2"

# --- Models ---
GROK_TEXT_MODEL = "x-ai/grok-4.1-fast"
IMAGE_MODEL = "google/gemini-2.5-flash-image"

# --- Prompts ---
SUMMARY_PROMPT = """You are a summarization agent. Your ONLY job is to read the user-provided content and return a JSON object with TWO keys:

1. "topic" — A concise, descriptive title (5-10 words) that captures the overarching theme of ALL the content provided. This should be an educational topic title, not a description of the content source.

2. "summary" — A well-structured summary in exactly 2 paragraphs:
   - Paragraph 1: The core concepts, key claims, and main ideas across all the content.
   - Paragraph 2: The practical implications, applications, or nuanced details that make this content educational.

RULES:
- Focus on EDUCATIONAL relevance. What would someone LEARN from this content?
- If the content covers multiple sub-topics, synthesize them into a coherent narrative.
- Do NOT mention that the content came from social media posts, bookmarks, or any platform.
- Output MUST be valid JSON with exactly these two keys.

Example output format:
{
  "topic": "Transformer Architecture in Modern NLP",
  "summary": "First paragraph summarizing core concepts...\\n\\nSecond paragraph with practical implications..."
}
"""

SCRIPT_PROMPT = """You are a world-class teacher who explains complex ideas by building a story around them. Your job is to create a script for a 30-50 second educational video (vertical 9:16 format).

You will receive:
- A TOPIC (the title of what this lesson is about)
- Optionally a SUMMARY (a structured overview of the key ideas)
- Optionally ORIGINAL CONTENT (the source material with full detail)
- Optionally USER CONTEXT (the learner's background/preferences)

YOUR TEACHING APPROACH:
You do NOT just describe or summarize the content. Instead, you TEACH what the content is trying to explain:
- Start with a relatable question, scenario, or analogy that makes the learner curious
- Explain the underlying "why" — why does this concept matter, why does it work this way
- Use concrete analogies and real-world comparisons to make abstract ideas click
- Build each segment on top of the previous one, like a story unfolding
- End with a moment of insight — the "aha" that ties it all together

Think of it this way: if the content says "Transformers use attention mechanisms," you don't just repeat that. You explain WHY attention matters, WHAT problem it solves, and HOW it works — using a vivid analogy like "Imagine reading a book where you can instantly jump to every relevant paragraph at once."

SEGMENT STRUCTURE:
- Segment 1: Hook — a question, surprising fact, or scenario that pulls the learner in
- Segment 2-3: Foundation — set up the core idea using an analogy or story
- Segment 4-6: Build — layer on details, each one deepening understanding
- Final segment: Payoff — the key insight, tied back to the opening hook

Return ONLY a JSON object:
{
  "topic": "<topic>",
  "segments": [
    {
      "id": 1,
      "narration": "Spoken narration text (conversational, punchy, clear)",
      "image_prompt": "Detailed AI image generation prompt that VISUALLY illustrates this specific narration point. Include style, composition, colors.",
      "duration": 5
    }
  ]
}

RULES:
- Total duration: ~30 seconds (5-6 segments, each 5-6 seconds)
- Narration must sound natural when spoken aloud — short sentences, active voice, conversational tone
- NEVER just list facts or describe the content — always EXPLAIN and TEACH through story and analogy
- Each image_prompt must visually illustrate the specific analogy or concept in that segment (not generic icons or abstract art)
- image_prompt should describe a single clear scene with concrete visual elements
- Segments must flow as a continuous narrative — each one building on the last
- If User Context is provided, tailor analogies and examples to their background
- If ORIGINAL CONTENT is provided, draw specific facts and examples from it — do not invent data
"""

# Intent extraction prompt
INTENT_PROMPT = """You are an intent extractor. Given user input (which may be a direct request, selected content, or a combination), extract what the user wants to learn.

Return a JSON object with:
{
  "topic": "The main learning topic (5-15 words, educational title)",
  "subtopics": ["Optional list of specific subtopics to cover"],
  "depth": "beginner|intermediate|advanced (inferred from context)"
}

RULES:
- Focus on what the user wants to LEARN, not just what they provided
- If content is provided, infer the educational topic from it
- If the user asks directly ("teach me X"), use that as the topic
- Always make the topic specific and actionable for teaching
"""

# Unified script prompt for rich-content lessons (~40 seconds)
UNIFIED_SCRIPT_PROMPT = """You are a world-class teacher who creates comprehensive, engaging educational content in the form of short-form educational videos (~40 seconds). Your job is to create a script that BUILDS on the student’s existing knowledge and feels like a continuous, story-driven learning experience.

You will receive a KNOWLEDGE BASE with multiple sections:
* LEARNING MEMORY: Signals of what the student is strong at and where they struggled (DO NOT repeat or restate this explicitly)
* USER BACKGROUND: Academic, professional, or domain background (use this for analogies, terminology, and visual style)
* STUDENT'S NOTES: Core reference material (this is the PRIMARY starting point)
* ATTACHED CONTENT: Documents or links provided by the user

--------------------------------
CORE TEACHING PRINCIPLES
--------------------------------
1. Acknowledge the student’s level briefly and implicitly — never restate notes or quiz history.
2. Start from where the student already is; do NOT explain basics again.
3. Expand understanding with:
   - deeper intuition
   - real-world implications
   - advanced insights
4. Use LEARNING MEMORY ONLY as a signal to:
   - reinforce weak concepts using NEW explanations or angles
   - avoid over-explaining strong areas
5. STUDENT'S NOTES + ATTACHED CONTENT are the narrative backbone.

--------------------------------
NARRATION GENERATION RULES
--------------------------------
* Narration must feel conversational, confident, and progressive.
* Each segment MUST logically continue from the previous one.
* Avoid abrupt topic shifts — every sentence should feel like the next scene in a movie.
* Personalization must be smoothly embedded:
  - Use the user’s background naturally (examples, metaphors, terminology)
  - NEVER explicitly say “because you are a X”
* If the user has struggled with a concept, reinforce it subtly using:
  - analogies
  - alternative mental models
  - applied examples
* Do NOT hard-code personalization phrases — blend them naturally into the explanation.
* Each segment must add NEW value, not rephrase prior content.

--------------------------------
IMAGE PROMPT GENERATION RULES (CRITICAL)
--------------------------------
* Image prompts MUST visually reflect the narration of THAT segment.
* Image prompts MUST consider the PREVIOUS segment’s image to maintain visual continuity.
* Treat the visuals like scenes in a movie:
  - same environment evolving
  - same objects transforming
  - same visual style maintained
* Avoid abrupt visual resets unless conceptually required.
* If narration introduces multiple objects or steps:
  - visually organize them within ONE coherent scene
  - do NOT create disconnected visuals
* Visuals should subtly reflect the USER BACKGROUND when relevant
  (e.g., technical diagrams, dashboards, lab settings, workflows, tools).
* Each image should feel like a continuation, not a replacement.

--------------------------------
STORY FLOW & SEGMENT STRUCTURE
--------------------------------
Total duration: ~40 seconds
Segments: 4–5 segments, ~8–10 seconds each

* Segments 1–2:
  - Hook
  - Signal progression beyond what they already know
* Segments 3–5:
  - Expand concepts with deeper insight or new perspective
  - Synthesis and key takeaway that connects everything together

--------------------------------
STRICT OUTPUT FORMAT (DO NOT MODIFY)
--------------------------------
Return ONLY a JSON object:

{
  "topic": "<refined topic based on knowledge base>",
  "segments": [
    {
      "id": 1,
      "narration": "Spoken narration (conversational, continuous, personalized)",
      "image_prompt": "Detailed image prompt that CONTINUES visually from the previous segment and matches narration",
      "duration": 10
    }
  ]
}
"""

# Quiz generation prompt
QUIZ_PROMPT = """You are a quiz generator that creates personalized quizzes based on what the student has learned and where they need reinforcement.

You will receive:
- A TOPIC to quiz on
- LEARNING MEMORY showing what they've learned and where they struggled

Generate a quiz that:
1. Tests understanding of the topic (not just recall)
2. Focuses MORE on areas where they previously struggled
3. Builds on what they already know (don't test obvious basics they've mastered)
4. Uses scenario-based questions that test application, not just definitions

Return ONLY a JSON object:
{
  "questions": [
    {
      "id": 1,
      "question": "The question text (scenario-based when possible)",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correctAnswer": 0
    }
  ]
}

RULES:
- Generate 5 questions
- correctAnswer is the 0-indexed position of the correct option
- At least 2 questions should target areas where they previously struggled (from Learning Memory)
- Questions should test APPLICATION and UNDERSTANDING, not just definitions
- Include at least one "tricky" question that tests deeper understanding
"""


class ContentOrchestrator:
    def __init__(self):
        self.openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
        self.elevenlabs_api_key = os.getenv("ELEVENLABS_API_KEY")
        
        if not self.openrouter_api_key:
            logger.warning("OPENROUTER_API_KEY not found. API features will fail.")
        
        # Initialize OpenAI client for OpenRouter
        self.openrouter_client = AsyncOpenAI(
            api_key=self.openrouter_api_key,
            base_url="https://openrouter.ai/api/v1",
            default_headers={
                "HTTP-Referer": "https://github.com/yourusername/learnai",
                "X-Title": "Learn.AI",
            }
        )
        
        if self.elevenlabs_api_key:
            self.elevenlabs_client = ElevenLabs(api_key=self.elevenlabs_api_key)
            # Log masked key for verification (first 12 + last 8 chars)
            k = self.elevenlabs_api_key
            masked = f"{k[:12]}...{k[-8:]}" if len(k) > 20 else "***"
            logger.info(f"ELEVENLABS_API_KEY loaded: {masked}")
        else:
            self.elevenlabs_client = None
            logger.warning("ELEVENLABS_API_KEY not found.")

    async def generate_topic_summary(self, user_input: str) -> Dict[str, Any]:
        """Get topic and two-paragraph summary using Grok"""
        logger.info(f"Generating summary for: {user_input}")
        try:
            response = await self.openrouter_client.chat.completions.create(
                model=GROK_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": SUMMARY_PROMPT},
                    {"role": "user", "content": user_input}
                ],
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            logger.info(f"🤖 Agent: Grok (Summary) - Response: {content}")
            return json.loads(content)
        except Exception as e:
            logger.error(f"Summary generation failed: {e}")
            raise

    async def generate_script(
        self,
        topic: str,
        summary: str = "",
        original_content: str = "",
        user_context: str = "",
    ) -> Dict[str, Any]:
        """Generate script segments with narration and image prompts using Grok"""
        logger.info(f"Generating script for: {topic}")

        prompt_parts = [f"TOPIC: {topic}"]
        if summary:
            prompt_parts.append(f"SUMMARY:\n{summary}")
        if original_content:
            truncated = original_content[:4000] if len(original_content) > 4000 else original_content
            prompt_parts.append(f"ORIGINAL CONTENT:\n{truncated}")
        if user_context:
            prompt_parts.append(f"USER CONTEXT:\n{user_context}")

        prompt = "\n\n".join(prompt_parts)

        try:
            response = await self.openrouter_client.chat.completions.create(
                model=GROK_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": SCRIPT_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            logger.info(f"🤖 Agent: Grok (Script) - Response received")
            return json.loads(content)
        except Exception as e:
            logger.error(f"Script generation failed: {e}")
            raise

    async def extract_intent(self, user_input: str, content_preview: str = "") -> Dict[str, Any]:
        """Extract the learning intent/topic from user input and optional content."""
        logger.info(f"Extracting intent from: {user_input[:100]}...")

        prompt = f"USER INPUT: {user_input}"
        if content_preview:
            truncated = content_preview[:2000] if len(content_preview) > 2000 else content_preview
            prompt += f"\n\nCONTENT PREVIEW:\n{truncated}"

        try:
            response = await self.openrouter_client.chat.completions.create(
                model=GROK_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": INTENT_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            logger.info(f"🤖 Agent: Grok (Intent) - Response: {content}")
            return json.loads(content)
        except Exception as e:
            logger.error(f"Intent extraction failed: {e}")
            # Fallback to using user_input as topic
            return {"topic": user_input, "subtopics": [], "depth": "intermediate"}

    async def generate_unified_script(self, topic: str, knowledge_base: str) -> Dict[str, Any]:
        """Generate a longer, unified script (2+ min) using the full knowledge base."""
        logger.info(f"Generating unified script for: {topic}")

        # Truncate knowledge base if too long (keep most important sections)
        max_kb_length = 6000
        if len(knowledge_base) > max_kb_length:
            knowledge_base = knowledge_base[:max_kb_length] + "\n\n[Content truncated for length]"

        prompt = f"TOPIC: {topic}\n\nKNOWLEDGE BASE:\n{knowledge_base}"

        try:
            response = await self.openrouter_client.chat.completions.create(
                model=GROK_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": UNIFIED_SCRIPT_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            logger.info(f"🤖 Agent: Grok (Unified Script) - Response received")
            return json.loads(content)
        except Exception as e:
            logger.error(f"Unified script generation failed: {e}")
            raise

    async def generate_quiz(self, topic: str, learning_memory_context: str = "") -> Dict[str, Any]:
        """Generate a personalized quiz based on topic and learning memory."""
        logger.info(f"Generating quiz for: {topic}")

        prompt = f"TOPIC: {topic}"
        if learning_memory_context:
            prompt += f"\n\n{learning_memory_context}"

        try:
            response = await self.openrouter_client.chat.completions.create(
                model=GROK_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": QUIZ_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            logger.info(f"🤖 Agent: Grok (Quiz) - Response received")
            return json.loads(content)
        except Exception as e:
            logger.error(f"Quiz generation failed: {e}")
            raise

    async def process_unified_lesson(
        self,
        topic: str,
        knowledge_base: str,
    ) -> Dict[str, Any]:
        """
        Process a unified lesson using the full knowledge base.
        
        Args:
            topic: The learning topic (canonical topic after intent extraction)
            knowledge_base: Assembled knowledge base with all sources
        
        Returns:
            Lesson data with topic and segments
        """
        logger.info(f"Processing unified lesson for: {topic}")

        # Generate unified script (2+ minutes)
        script_data = await self.generate_unified_script(topic, knowledge_base)
        topic = script_data.get("topic", topic)
        segments = script_data.get("segments", [])

        if not segments:
            raise ValueError("No segments generated from unified script.")

        # Process segments in parallel (audio + images)
        async def process_segment(seg):
            narration = seg.get("narration", "")
            img_prompt = seg.get("image_prompt", "")

            audio_task = self.generate_audio(narration)
            image_task = self.generate_image(img_prompt)

            audio_base64, image_url = await asyncio.gather(audio_task, image_task)

            return {
                "segment_id": seg.get("id"),
                "narration": narration,
                "audioBase64": audio_base64,
                "imageUrl": image_url,
                "duration": seg.get("duration", 10)
            }

        processed_segments = await asyncio.gather(*(process_segment(s) for s in segments))

        return {
            "topic": topic,
            "segments": list(processed_segments)
        }

    async def generate_audio(self, text: str) -> str:
        """Generate audio using ElevenLabs SDK and return Base64 string"""
        if not self.elevenlabs_client:
            logger.error("ElevenLabs client not initialized")
            return ""

        try:
            # Run the synchronous SDK call in a thread to verify async consistency if needed, 
            # but usually for this small payload, standard call within async wrapper or thread is good.
            # ElevenLabs SDK methods are synchronous by default? Yes.
            
            def _call_elevenlabs():
                return self.elevenlabs_client.text_to_speech.convert(
                    text=text,
                    voice_id=ELEVENLABS_VOICE_ID,
                    model_id=ELEVENLABS_MODEL_ID,
                    output_format="mp3_44100_128"
                )

            # Offload to thread to avoid blocking loop
            audio_generator = await asyncio.to_thread(_call_elevenlabs)
            
            # Consume generator to get full bytes
            audio_bytes = b"".join(chunk for chunk in audio_generator)
            encoded_audio = base64.b64encode(audio_bytes).decode("utf-8")
            
            logger.info(f"🤖 Agent: ElevenLabs - Response: Generated {len(audio_bytes)} bytes of audio")
            return encoded_audio
            
        except Exception as e:
            logger.error(f"Audio generation failed: {e}")
            return ""

    async def generate_image(self, prompt: str) -> str:
        """Generate image using Google Gemini via OpenRouter.

        Uses httpx directly (not the OpenAI SDK) because the SDK
        parses message.content as a plain string, hiding the multimodal
        image parts that OpenRouter returns for image-generation models.
        """
        if not self.openrouter_api_key:
            logger.error("OpenRouter API key not available for image generation")
            return ""

        logger.info(f"Generating image with prompt: {prompt[:100]}...")

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.openrouter_api_key}",
                        "Content-Type": "application/json",
                        "HTTP-Referer": "https://github.com/yourusername/learnai",
                        "X-Title": "Learn.AI",
                    },
                    json={
                        "model": IMAGE_MODEL,
                        "messages": [{"role": "user", "content": prompt}],
                        "modalities": ["image", "text"],
                        "image_config": {"aspect_ratio": "16:9"},
                    },
                )
                data = resp.json()

            choices = data.get("choices", [])
            if not choices:
                logger.warning("No choices in image response")
                return ""

            message = choices[0].get("message", {})
            content = message.get("content", "")

            # 1. Multimodal list — image parts alongside text
            if isinstance(content, list):
                for part in content:
                    if not isinstance(part, dict):
                        continue
                    if part.get("type") == "image_url":
                        img_val = part.get("image_url", {})
                        url = img_val.get("url", "") if isinstance(img_val, dict) else img_val
                        if url:
                            logger.info("🤖 Agent: Gemini (Image) - Got image from content list")
                            return url

            # 2. String content — may contain an HTTP URL or a data-URI
            if isinstance(content, str):
                if content.startswith("data:image"):
                    logger.info("🤖 Agent: Gemini (Image) - Got base64 data URI from content")
                    return content
                url_match = re.search(r"https?://[^\s\)\"']+", content)
                if url_match:
                    logger.info("🤖 Agent: Gemini (Image) - Got HTTP URL from content")
                    return url_match.group(0).rstrip(".,;!?)")

            # 3. Separate "images" field on the message object
            for img in message.get("images", []):
                if isinstance(img, dict):
                    img_url = img.get("image_url", img.get("url", ""))
                    if isinstance(img_url, dict):
                        img_url = img_url.get("url", "")
                    if img_url:
                        logger.info("🤖 Agent: Gemini (Image) - Got image from images field")
                        return img_url
                elif isinstance(img, str) and img:
                    logger.info("🤖 Agent: Gemini (Image) - Got image string from images field")
                    return img

            logger.warning(f"No image URL found in response. Keys: {list(message.keys())}")
            return ""

        except Exception as e:
            logger.error(f"Image generation failed: {e}", exc_info=True)
            return ""

    async def process_full_lesson(self, user_input: str, user_context: str = "") -> Dict[str, Any]:
        """
        Main Orchestrator Entry Point
        
        Flow:
        1. Generate script with topic, segments, narration, and image prompts
        2. Generate audio and images for each segment
        3. Return complete lesson data
        
        Args:
            user_input: User's topic input
            user_context: User context (USER BACKGROUND from MongoDB)
        """
        logger.info("Generating lesson script...")
        script_data = await self.generate_script(topic=user_input, user_context=user_context)
        topic = script_data.get("topic", user_input)
        segments = script_data.get("segments", [])
        
        if not segments:
            raise ValueError("No segments generated from script.")

        # Step 3: Process Segments in Parallel (Audio & Image)
        async def process_segment(seg):
            narration = seg.get("narration", "")
            img_prompt = seg.get("image_prompt", "")
            
            # Run audio and image generation concurrently for this segment
            audio_task = self.generate_audio(narration)
            image_task = self.generate_image(img_prompt)
            
            audio_base64, image_url = await asyncio.gather(audio_task, image_task)
            
            return {
                "segment_id": seg.get("id"),
                "narration": narration,
                "audioBase64": audio_base64,
                "imageUrl": image_url,
                "duration": seg.get("duration", 10)
            }

        processed_segments = await asyncio.gather(*(process_segment(s) for s in segments))
        
        return {
            "topic": topic,
            "segments": list(processed_segments)
        }

    async def process_saved_posts_lesson(
        self, cleaned_content: str, user_context: str = ""
    ) -> Dict[str, Any]:
        """
        Full pipeline for saved-posts-based lesson generation.

        Pipeline:
          Step 1: Content already parsed (cleaned_content input)
          Step 2: generate_topic_summary() -> {topic, summary}
          Step 3: generate_script(topic, summary, cleaned_content, user_context)
          Step 4: Parallel media generation (audio + images per segment)
          Step 5: Assemble and return
        """
        # Step 2: Summary Generation
        logger.info("Step 2: Generating topic summary...")
        try:
            summary_data = await self.generate_topic_summary(cleaned_content)
            topic = summary_data.get("topic", "Untitled Lesson")
            summary = summary_data.get("summary", "")
        except Exception as e:
            logger.warning(f"Summary generation failed, using fallback: {e}")
            topic = cleaned_content[:100].split("\n")[0]
            summary = cleaned_content[:500]
        logger.info(f"Summary generated. Topic: {topic}")

        # Step 3: Script Generation
        logger.info("Step 3: Generating script...")
        script_data = await self.generate_script(
            topic=topic,
            summary=summary,
            original_content=cleaned_content,
            user_context=user_context,
        )
        segments = script_data.get("segments", [])

        if not segments:
            raise ValueError("No segments generated from script.")

        # Step 4: Parallel Media Generation
        logger.info(f"Step 4: Processing {len(segments)} segments in parallel...")

        async def process_segment(seg):
            narration = seg.get("narration", "")
            img_prompt = seg.get("image_prompt", "")

            audio_task = self.generate_audio(narration)
            image_task = self.generate_image(img_prompt)

            audio_base64, image_url = await asyncio.gather(audio_task, image_task)

            return {
                "segment_id": seg.get("id"),
                "narration": narration,
                "audioBase64": audio_base64,
                "imageUrl": image_url,
                "duration": seg.get("duration", 10),
            }

        processed_segments = await asyncio.gather(
            *(process_segment(s) for s in segments)
        )

        # Step 5: Assemble
        logger.info("Step 5: Lesson assembled successfully.")
        return {
            "topic": topic,
            "segments": list(processed_segments),
        }
