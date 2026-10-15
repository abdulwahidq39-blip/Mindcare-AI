# ============================================================
# MindCare AI — Clinical Protocol Knowledge Base
# Frameworks: CBT, DBT, Polyvagal Theory, Motivational Interviewing
# ============================================================

from typing import Dict, Any, List

# ------------------------------------------------------------
# 1. CBT EXERCISES (Cognitive Behavioral Therapy)
# ------------------------------------------------------------

def get_cbt_thought_record() -> Dict[str, Any]:
    return {
        "title": "CBT Thought Record Exercise",
        "framework": "CBT",
        "steps": [
            "1. Situation: Briefly identify what triggered this distress (where were you, who was there).",
            "2. Automatic Thought: What exact thought crossed your mind? (e.g., 'I will completely fail', 'Nobody cares about me').",
            "3. Cognitive Distortion: Identify the mental trap (e.g., Catastrophizing, All-or-Nothing thinking, Mind Reading).",
            "4. Evidence For: What concrete facts support this thought?",
            "5. Evidence Against: What facts contradict this thought or suggest another perspective?",
            "6. Balanced Perspective: Formulate a balanced, realistic replacement thought (e.g., 'This is difficult, but I have navigated tough situations before')."
        ],
        "reflection_prompt": "What is one small piece of evidence that contradicts your worst-case thought right now?"
    }

def get_behavioral_activation() -> Dict[str, Any]:
    return {
        "title": "Behavioral Activation — Micro-Step Action",
        "framework": "CBT",
        "steps": [
            "1. Recognize the inertia: Depression whispers that you need to feel motivated before acting. In behavioral activation, action precedes motivation.",
            "2. Choose a micro-step: Pick a task so small it feels almost effortless (e.g., drink one glass of water, open the curtains, stretch for 60 seconds).",
            "3. Execute without expectation: Do the action purely to engage with your environment, not to evaluate your performance.",
            "4. Acknowledge completion: Take a moment to register that you took control of your immediate surroundings."
        ],
        "reflection_prompt": "What is one micro-action you can do in the next 5 minutes that requires less than 2 minutes of effort?"
    }

def get_cognitive_reframing(distortion: str = "Catastrophizing") -> Dict[str, Any]:
    return {
        "title": f"Cognitive Reframing — Disarming {distortion}",
        "framework": "CBT",
        "steps": [
            f"1. Name the distortion: Notice that your brain is engaging in {distortion}.",
            "2. The Best / Worst / Most Likely test:",
            "   • What is the absolute worst that could happen?",
            "   • What is the best possible outcome?",
            "   • What is the most realistic, probable outcome?",
            "3. Coping contingency: If the difficult outcome happens, what are 2 practical ways you would cope?"
        ],
        "reflection_prompt": "If you look at the middle ground between the worst-case and best-case, what is the most likely reality?"
    }

# ------------------------------------------------------------
# 2. DBT EXERCISES (Dialectical Behavior Therapy)
# ------------------------------------------------------------

def get_tipp_skills() -> Dict[str, Any]:
    return {
        "title": "DBT TIPP Skills for Crisis & Acute Distress",
        "framework": "DBT",
        "steps": [
            "T - Temperature: Splash cold water on your face or hold an ice cube to stimulate the mammalian dive reflex and drop heart rate.",
            "I - Intense Exercise: Engage in 60 seconds of vigorous movement (jumping jacks, fast walking) to discharge fight-or-flight energy.",
            "P - Paced Breathing: Inhale slowly for 4 seconds, exhale smoothly for 6-8 seconds to activate parasympathetic braking.",
            "P - Paired Muscle Relaxation: Tense your shoulders or fists for 5 seconds, then deliberately release and notice the warmth."
        ],
        "reflection_prompt": "Can you try cooling your face with water or doing 5 slow, extended exhales right now?"
    }

def get_stop_skill() -> Dict[str, Any]:
    return {
        "title": "DBT S.T.O.P. Skill",
        "framework": "DBT",
        "steps": [
            "S - Stop! Do not react immediately or say what first comes to mind. Freeze for just a moment.",
            "T - Take a step back: Physically step away or close your eyes. Take a deep, gentle breath.",
            "O - Observe: What is happening inside you? What emotions and body sensations are present without judging them?",
            "P - Proceed mindfully: Ask yourself: 'What is the most effective next step for my long-term wellbeing?'"
        ],
        "reflection_prompt": "Take a 10-second pause right now. What is your body physically feeling in this exact second?"
    }

def get_radical_acceptance() -> Dict[str, Any]:
    return {
        "title": "DBT Radical Acceptance Practice",
        "framework": "DBT",
        "steps": [
            "1. Acknowledge reality: Pain is an inevitable part of life, but suffering is pain multiplied by resistance.",
            "2. Notice the fight: Notice phrases like 'This shouldn't be happening' or 'It's not fair'.",
            "3. Open your hands: Turn your palms upward in a willing posture.",
            "4. Whisper reality: Say to yourself: 'This is the reality right now. I don't have to like it, but I accept that it exists so I can move forward.'"
        ],
        "reflection_prompt": "What is one current situation that you are spending energy fighting against rather than accepting?"
    }

# ------------------------------------------------------------
# 3. POLYVAGAL & SOMATIC REGULATION EXERCISES
# ------------------------------------------------------------

def get_physiological_sigh() -> Dict[str, Any]:
    return {
        "title": "Physiological Sigh (Rapid Sympathetic Down-Regulation)",
        "framework": "Polyvagal Theory",
        "steps": [
            "1. Take a deep breath in through your nose.",
            "2. At the top of the breath, take a sharp second 'sip' of air to fully expand collapsed alveoli in your lungs.",
            "3. Release all the air slowly and completely through your mouth with a soft sigh.",
            "4. Repeat this 2 to 3 times in a row."
        ],
        "reflection_prompt": "Notice how your heart and shoulders feel after completing two physiological sighs."
    }

def get_478_breathing() -> Dict[str, Any]:
    return {
        "title": "4-7-8 Parasympathetic Vagal Reset",
        "framework": "Polyvagal Theory",
        "steps": [
            "1. Empty your lungs completely through your mouth.",
            "2. Inhale quietly through your nose for a count of 4.",
            "3. Gently hold your breath for a count of 7.",
            "4. Exhale completely through your mouth with a whoosh sound for a count of 8.",
            "5. Repeat this cycle 4 times."
        ],
        "reflection_prompt": "Focus on making the exhale slow and steady. How did the extended exhale feel?"
    }

def get_54321_grounding() -> Dict[str, Any]:
    return {
        "title": "5-4-3-2-1 Sensory Grounding (Overcoming Dorsal Shutdown & Dissociation)",
        "framework": "Polyvagal / Somatic",
        "steps": [
            "👀 5 things you can see around you (notice colors, shapes, light reflections).",
            "✋ 4 things you can physically feel (the chair beneath you, fabric of your shirt, feet on the floor).",
            "👂 3 things you can hear right now (ambient room hum, distant traffic, your own breathing).",
            "👃 2 things you can smell (fresh air, coffee, clothing).",
            "👅 1 thing you can taste (or take a gentle sip of water)."
        ],
        "reflection_prompt": "Name 3 specific items you can see right in front of you right now."
    }

def get_orienting_exercise() -> Dict[str, Any]:
    return {
        "title": "Somatic Orienting Response",
        "framework": "Polyvagal Theory",
        "steps": [
            "1. Allow your eyes to slowly scan the room from left to right.",
            "2. Let your head turn gently with your gaze.",
            "3. Find an object in the room that has a pleasant color or texture.",
            "4. Rest your gaze on it for 10 seconds, reminding your nervous system: 'Here, in this room, I am physically safe.'"
        ],
        "reflection_prompt": "What object did you rest your gaze upon, and what texture does it have?"
    }

def get_ventral_maintenance() -> Dict[str, Any]:
    return {
        "title": "Ventral Vagal Cultivation & Gratitude Practice",
        "framework": "Polyvagal / Positive Psychology",
        "steps": [
            "1. Savor the moment: When your nervous system is in Ventral Vagal (calm, connected), take 30 seconds to truly let the ease sink in.",
            "2. Micro-gratitude: Name 3 specific moments from today that were pleasant, no matter how small.",
            "3. Social connection: Send a kind message or reach out to someone you value.",
            "4. Value alignment: Identify one personal value (creativity, kindness, curiosity) to express today."
        ],
        "reflection_prompt": "What is one small thing that went well or brought you peace today?"
    }

# ------------------------------------------------------------
# 4. CLINICAL PATTERN INTERRUPTIONS
# ------------------------------------------------------------

def get_reassurance_interruption() -> Dict[str, Any]:
    return {
        "title": "Tolerating Uncertainty (Reassurance Seeking Interruption)",
        "framework": "CBT / ERP (Exposure and Response Prevention)",
        "guidance": (
            "Notice the strong urge to ask: 'Is this normal? Am I going to be okay?' "
            "Seeking reassurance provides temporary relief, but it strengthens the anxiety loop long-term. "
            "Instead of proving certainty, the goal is building confidence that you can handle uncertainty."
        ),
        "steps": [
            "1. Label the urge: 'This is my anxiety demanding 100% guarantee.'",
            "2. Delay response: Wait 5 minutes before checking symptoms or seeking confirmation.",
            "3. Affirm self-efficacy: 'I don't need a guarantee right this second. I can tolerate this uncomfortable feeling for a few minutes.'"
        ],
        "reflection_prompt": "Can you sit with the uncertainty for just 3 minutes without researching or checking?"
    }

def get_second_flash_disarmament() -> Dict[str, Any]:
    return {
        "title": "Disarming the 'Second Flash' (Dr. Claire Weekes Method)",
        "framework": "CBT / Somatic Desensitization",
        "guidance": (
            "The 'First Flash' is the body's initial autonomic surge: the racing heart, adrenaline, or dizziness. "
            "The 'Second Flash' is your mind's reaction to the sensation: 'What if I faint? What if I lose control? Make it stop!' "
            "The First Flash is harmless biology; the Second Flash is what turns a sensation into panic."
        ),
        "steps": [
            "1. Welcome the First Flash: 'My body had an adrenaline surge. It is just physical energy.'",
            "2. Refuse the Second Flash: Drop the struggle. Do not add 'What if?' to the feeling.",
            "3. Let time pass: Adrenaline has a natural half-life of 2 to 3 minutes when you stop feeding it catastrophic thoughts."
        ],
        "reflection_prompt": "Can you allow your body to feel the physical adrenaline surge without adding any 'What if?' thoughts to it?"
    }

def get_safety_behavior_reduction() -> Dict[str, Any]:
    return {
        "title": "Safety Behavior Awareness & Graduated Exposure",
        "framework": "CBT Exposure",
        "guidance": (
            "Safety behaviors (like needing someone with you, sitting near the exit, or constantly checking your pulse) "
            "trick your brain into believing you only survived because of the behavior, keeping fear alive."
        ),
        "steps": [
            "1. Identify the behavior: Notice what you feel you 'must' do to stay safe.",
            "2. Test dropping it slightly: Experiment with reducing reliance on it in a small, manageable step.",
            "3. Collect the evidence: Observe that your body returned to baseline on its own."
        ],
        "reflection_prompt": "What is one small safety behavior you can begin to loosen your grip on today?"
    }

def get_five_f_intervention(f_type: str) -> Dict[str, Any]:
    strategies = {
        "FIGHT": {
            "name": "Fight Reaction (Battling the Anxiety)",
            "message": "When you try to 'fight' anxiety or 'battle' panic, you treat your own body as an enemy, creating more adrenaline.",
            "shift": "Shift from battling to allowing: Floating with the sensations rather than fighting against them."
        },
        "FLIGHT": {
            "name": "Flight Reaction (Urge to Escape)",
            "message": "Fleeing the situation reinforces the idea that the situation was dangerous. You take your nervous system with you wherever you go.",
            "shift": "Shift to pausing: Stay in the spot for 2 minutes before choosing your next move."
        },
        "FREEZE": {
            "name": "Freeze Reaction (Paralysis / Inability to Move)",
            "message": "Freezing is an evolutionary dorsal protective mechanism when the system feels overwhelmed.",
            "shift": "Shift to micro-movement: Gently wiggle your toes, roll your wrists, and feel the ground."
        },
        "FAWN": {
            "name": "Fawn Reaction (Urgent Need for External Reassurance)",
            "message": "Fawning manifests as an immediate compulsion to call someone or seek validation to feel safe.",
            "shift": "Shift to internal anchoring: Place a hand on your chest, breathe, and validate your own safety first."
        },
        "FIX": {
            "name": "Fix Reaction (Frantic Technique Overuse)",
            "message": "Trying 5 breathing techniques frantically to 'force the panic to stop' turns coping tools into safety behaviors.",
            "shift": "Shift to non-doing: Do nothing to 'fix' it for 60 seconds. Let the feeling exist without wrestling it."
        }
    }
    return strategies.get(f_type, {
        "name": "Autonomic Reaction",
        "message": "Your nervous system has entered a protective survival mode.",
        "shift": "Ground yourself with slow breathing."
    })

