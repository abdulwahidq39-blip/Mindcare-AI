# ============================================================
# MindCare AI — ByeByePanic (Shaan Kassam) Recovery Framework
# Source: YouTube @byebyepanic
# Core Model: Nervous System Retraining & Desensitization
# ============================================================

from typing import Dict, Any, List, Optional

# ------------------------------------------------------------
# 1. CURATED BYEBYEPANIC VIDEO RESOURCE LIBRARY
# ------------------------------------------------------------
BYEBYEPANIC_RESOURCES = [
    {
        "id": "emotional_story",
        "title": "How I Healed My Anxiety Forever (My Emotional Story)",
        "channel": "ByeByePanic (Shaan Kassam)",
        "url": "https://www.youtube.com/@byebyepanic",
        "topic": "Recovery Journey & Overcoming Agoraphobia",
        "key_takeaway": "Anxiety is not an illness to cure; it is a sensitized nervous system that heals when you stop treating it like an enemy."
    },
    {
        "id": "second_flash",
        "title": "The Second Flash: Stop Adding Fear to Fear",
        "channel": "ByeByePanic (Shaan Kassam)",
        "url": "https://www.youtube.com/@byebyepanic",
        "topic": "Second Flash & Claire Weekes Method",
        "key_takeaway": "The First Flash is involuntary adrenaline. The Second Flash is your catastrophic 'What if?' reaction. Stop adding the second flash."
    },
    {
        "id": "five_fs_fix",
        "title": "The 5 F's of Anxiety: Why the 'Fix' Response Traps You",
        "channel": "ByeByePanic (Shaan Kassam)",
        "url": "https://www.youtube.com/@byebyepanic",
        "topic": "The 5 Fs (Fight, Flight, Freeze, Fawn, Fix)",
        "key_takeaway": "Frantically doing techniques to 'force the panic to stop' is the Fix trap. Coping techniques turn into safety behaviors when used out of fear."
    },
    {
        "id": "physical_sensations",
        "title": "How to Handle Physical Anxiety Symptoms (Heart, Dizziness, Brain Fog)",
        "channel": "ByeByePanic (Shaan Kassam)",
        "url": "https://www.youtube.com/@byebyepanic",
        "topic": "Somatic Desensitization",
        "key_takeaway": "Symptoms are uncomfortable, but they are not dangerous. Let them exist in the background while you focus on what is in front of you."
    },
    {
        "id": "reassurance_trap",
        "title": "How to Break the Reassurance & Googling Trap",
        "channel": "ByeByePanic (Shaan Kassam)",
        "url": "https://www.youtube.com/@byebyepanic",
        "topic": "Health Anxiety & Reassurance Seeking",
        "key_takeaway": "Seeking reassurance gives 5 minutes of relief and 5 days of doubt. Build your capacity to sit with uncertainty."
    },
    {
        "id": "life_participation",
        "title": "The Life Participation Rule: Live Your Life to Heal Anxiety",
        "channel": "ByeByePanic (Shaan Kassam)",
        "url": "https://www.youtube.com/@byebyepanic",
        "topic": "Life Participation & Avoidance Index",
        "key_takeaway": "Do not wait for anxiety to disappear to live your life. Live your life with the symptoms, and the amygdala will naturally learn it is safe."
    }
]

# ------------------------------------------------------------
# 2. SHAAN KASSAM CLINICAL DESENSITIZATION MODULES
# ------------------------------------------------------------

def get_byebyepanic_second_flash_guide() -> Dict[str, Any]:
    return {
        "title": "ByeByePanic: Disarming the First & Second Flash",
        "author": "Shaan Kassam (@byebyepanic)",
        "framework": "Nervous System Retraining",
        "philosophy": (
            "Your nervous system is sensitized. When a trigger happens, you experience the 'First Flash'—a sudden burst "
            "of adrenaline, heart racing, dizzy spells, or chest tightness. This is 100% involuntary and harmless.\n"
            "The 'Second Flash' is what happens 2 seconds later: 'Oh no, what if I faint? What if I die? Make it stop!'\n"
            "The Second Flash is conscious fear added to biological sensation. If you drop the Second Flash, the First Flash "
            "naturally burns through its adrenaline and dissipates."
        ),
        "steps": [
            "1. Acknowledge the First Flash: 'My nervous system fired adrenaline. It feels uncomfortable, but I am safe.'",
            "2. Starve the Second Flash: Drop the questions. Do NOT ask 'What if?', do not check your pulse, do not google.",
            "3. Float and Continue: Allow the sensation to peak and fall like a wave while you gently return your attention to your current activity."
        ],
        "recommended_video": BYEBYEPANIC_RESOURCES[1],
        "reflection_prompt": "Can you let the adrenaline sit in your body for 3 minutes without giving it any 'What if?' fuel?"
    }

def get_byebyepanic_fix_response_guide() -> Dict[str, Any]:
    return {
        "title": "ByeByePanic: Breaking the 'Fix' Response Trap",
        "author": "Shaan Kassam (@byebyepanic)",
        "framework": "Desensitization & Non-Reaction",
        "philosophy": (
            "Most people with chronic anxiety are trapped in the 5th F: 'FIX'.\n"
            "When panic rises, you frantically try 4-7-8 breathing, drink water, check your pulse, use an app, or pace around. "
            "To your amygdala, that frantic action screams: 'THERE IS A LION IN THE ROOM! KEEP FIGHTING!'\n"
            "True recovery is not finding better tools to kill anxiety. True recovery is non-reaction—showing your brain that "
            "even when panic is at 10/10, there is no real emergency."
        ),
        "steps": [
            "1. Drop the tools: Stop using breathing exercises as emergency shields to force anxiety to vanish.",
            "2. Non-doing: Sit or stand still for 60 seconds. Do literally nothing to stop the feeling.",
            "3. Willingness: Tell your nervous system: 'Feel free to race, feel free to beat fast. I have nothing to fight.'"
        ],
        "recommended_video": BYEBYEPANIC_RESOURCES[2],
        "reflection_prompt": "What happens if you stop trying to fix or eliminate the anxiety for just 1 minute right now?"
    }

def get_byebyepanic_life_participation_guide() -> Dict[str, Any]:
    return {
        "title": "ByeByePanic: Increasing Life Participation & Dropping Avoidance",
        "author": "Shaan Kassam (@byebyepanic)",
        "framework": "Behavioral Proof Exposure",
        "philosophy": (
            "The common mistake is waiting for anxiety to be 0 before going back to work, driving, socializing, or living.\n"
            "The amygdala doesn't learn through positive affirmations or logic. It learns through BEHAVIORAL PROOF.\n"
            "When you participate in life WITH the anxiety, your brain watches you survive, and desensitization naturally occurs."
        ),
        "steps": [
            "1. Measure your Life Participation: Identify one place or activity you have been avoiding due to anxiety.",
            "2. Go anyway, expecting discomfort: Don't go expecting to feel calm. Go expecting anxiety to come along for the ride.",
            "3. Leave safety props behind: Drop the water bottle, the pulse monitor, or the exit-door positioning.",
            "4. Log the behavioral proof: Register that you lived through the event without catastrophe."
        ],
        "recommended_video": BYEBYEPANIC_RESOURCES[5],
        "reflection_prompt": "What is one valued activity you have been putting on hold until your anxiety 'gets better'?"
    }

def get_byebyepanic_video_recommendation(trigger: str) -> Optional[Dict[str, Any]]:
    """Return targeted ByeByePanic YouTube video recommendation based on patient state."""
    trigger_lower = trigger.lower()

    if any(k in trigger_lower for k in ["second flash", "what if", "panic", "fear of fear"]):
        return BYEBYEPANIC_RESOURCES[1]
    if any(k in trigger_lower for k in ["fix", "technique", "stop it", "make it stop"]):
        return BYEBYEPANIC_RESOURCES[2]
    if any(k in trigger_lower for k in ["heart", "dizzy", "chest", "symptom", "numb", "unreal", "depersonalization"]):
        return BYEBYEPANIC_RESOURCES[3]
    if any(k in trigger_lower for k in ["reassurance", "normal", "am i okay", "google", "doctor"]):
        return BYEBYEPANIC_RESOURCES[4]
    if any(k in trigger_lower for k in ["avoid", "can't go", "leave", "stuck at home", "agoraphobia"]):
        return BYEBYEPANIC_RESOURCES[5]

    return BYEBYEPANIC_RESOURCES[0]

