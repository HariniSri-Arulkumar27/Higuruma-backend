"""
Demo responses for testing without OpenAI API
"""

import re


DEMO_RESPONSES = {
    "en": {
        "default": """**Understanding Your Legal Question**

I can help with Indian law, but I need a bit more detail to give an accurate answer.

**Simple Explanation:**
Please include the specific issue (for example: drugs, theft, assault, bail, cybercrime, property, or family law) and a short context.

**Important Points:**
✅ Mention your state (if relevant)
✅ Mention whether this is preventive advice or an active case
✅ Share only non-sensitive details

**⚠️ Disclaimer:** This is general information only. Please consult a lawyer for your specific situation.
""",
        "ipc_420": """**IPC Section 420 - Cheating and Dishonestly Inducing Delivery of Property**

**What it covers:**
This section deals with cheating someone and dishonestly making them deliver property or valuable security.

**Punishment:**
- Imprisonment up to 7 years
- Fine
- Or both

**Key Elements:**
1. Deception or cheating
2. Dishonest intention
3. Delivery of property

**Common Examples:**
🔸 Online scams
🔸 Fake investment schemes
🔸 Fraudulent business deals
🔸 Credit card fraud

**Real Life Application:**
If someone lies to you and tricks you into giving them money or property, they can be charged under Section 420.

**⚠️ Note:** This is for educational purposes only. Consult a lawyer for legal advice.
""",
        "ipc_302": """**IPC Section 302 - Punishment for Murder**

**Definition:**
Murder is the unlawful killing of another person with intention or knowledge that the act is likely to cause death.

**Punishment:**
- Death penalty, OR
- Life imprisonment
- Also liable to fine

**Difference from Culpable Homicide:**
Murder has premeditation and intention to kill, while culpable homicide may lack full intention.

**Key Points:**
⚖️ Most serious offense in IPC
⚖️ Requires proof of intention
⚖️ Death penalty given in "rarest of rare" cases
⚖️ No bail in murder cases

**Related Sections:**
- Section 299: Culpable homicide
- Section 300: Murder definition
- Section 304: Culpable homicide not amounting to murder

**⚠️ Disclaimer:** This is general legal information. Seek professional legal counsel.
""",
        "self_defense_emergency": """Section Referenced:
Section 96, Section 97, and Section 100 of the Indian Penal Code (IPC) (legacy framework; corresponding protections continue under Indian criminal law).

Simple Explanation:
If someone is trying to attack you, you have a legal right of private defense. You may use reasonable force to protect yourself, but only to the extent necessary to stop immediate danger.

Example Scenario:
If a person suddenly attacks you with a weapon or tries to cause serious harm, you can defend yourself and move to a safe place, then contact police immediately.

Risk Level:
High

Important Warning:
Call emergency services immediately: 112 (or 100 in many areas). If safe, seek nearby public help, preserve evidence, and file a police complaint as soon as possible.

Disclaimer:
Higuruma provides general legal information and is not a substitute for professional legal advice.
""",
    "ndps_drugs": """Section Referenced:
Section 8(c), Section 20, Section 21, Section 22, and Section 27 of the Narcotic Drugs and Psychotropic Substances (NDPS) Act, 1985.

Simple Explanation:
Yes, using drugs is generally illegal in India under the NDPS Act. Possession, consumption, purchase, sale, and transport of narcotic drugs or psychotropic substances can attract criminal penalties. The punishment depends on the substance and quantity.

Example Scenario:
If a person is found consuming or carrying cannabis, heroin, or synthetic drugs without legal authorization, police can register a case under the NDPS Act and the person may face arrest, court proceedings, and punishment.

Risk Level:
High

Important Warning:
Drug offences can lead to imprisonment and fine. Avoid possession or use of banned substances. If this concerns an ongoing case, consult a qualified criminal lawyer immediately.

Disclaimer:
Higuruma provides general legal information and is not a substitute for professional legal advice.
"""
    },
    "ta": {
        "default": """**உங்கள் சட்ட கேள்வியைப் புரிந்துகொள்ளுதல்**

நான் இந்திய சட்டத் தகவலை வழங்க முடியும். ஆனால் துல்லியமான பதிலுக்கு இன்னும் சிறிது விவரம் தேவை.

**எளிய விளக்கம்:**
தயவுசெய்து உங்கள் பிரச்சினை எந்த சட்டத் துறையைச் சார்ந்தது என்பதை குறிப்பிடுங்கள் (உதா: போதைப்பொருள், திருட்டு, தாக்குதல், ஜாமீன், சைபர் குற்றம், சொத்து, குடும்ப சட்டம்).

**முக்கிய புள்ளிகள்:**
✅ சம்பவத்தின் சுருக்கம்
✅ மாநிலம் (தேவையானால்)
✅ தனிப்பட்ட ரகசிய விவரங்கள் இல்லாமல் கேள்வி

**⚠️ மறுப்பு:** இது பொதுவான தகவல் மட்டுமே. உங்கள் குறிப்பிட்ட சூழ்நிலைக்கு வழக்கறிஞரை அணுகவும்.
"""
    }
}

def get_demo_response(query: str, language: str = "en") -> str:
    """
    Get a demo response based on query keywords
    """
    query_lower = query.lower().strip()

    normalized_query = re.sub(r"[^a-z0-9\s]", " ", query_lower)
    tokens = set(normalized_query.split())
    
    # Check for specific IPC sections
    if "420" in query_lower:
        return DEMO_RESPONSES["en"].get("ipc_420", DEMO_RESPONSES["en"]["default"])
    elif "302" in query_lower:
        return DEMO_RESPONSES["en"].get("ipc_302", DEMO_RESPONSES["en"]["default"])
    elif any(
        keyword in query_lower
        for keyword in [
            "attack",
            "attacking",
            "assault",
            "hit me",
            "beat me",
            "hurt me",
            "trying to kill",
            "self defense",
            "self-defence",
            "self-defence",
            "threatening me",
            "someone is trying to attack me",
            "someone trying to attack me",
        ]
    ) or (
        tokens.intersection({"attack", "attacking", "assault", "threat", "threaten", "harm", "hurt", "kill", "fight"})
        and tokens.intersection({"me", "myself", "someone", "person", "now", "trying", "immediately"})
    ):
        return DEMO_RESPONSES["en"].get("self_defense_emergency", DEMO_RESPONSES["en"]["default"])
    elif any(
        keyword in query_lower
        for keyword in [
            "drug",
            "drugs",
            "narcotic",
            "psychotropic",
            "weed",
            "ganja",
            "cannabis",
            "cocaine",
            "heroin",
            "mdma",
        ]
    ) or (
        tokens.intersection({"drug", "drugs", "narcotic", "psychotropic", "weed", "ganja", "cannabis", "cocaine", "heroin", "mdma"})
        and tokens.intersection({"illegal", "legal", "use", "using", "consume", "consumption", "possession", "carry", "arrest", "punishment"})
    ):
        return DEMO_RESPONSES["en"].get("ndps_drugs", DEMO_RESPONSES["en"]["default"])
    
    # Return language-specific default
    lang_responses = DEMO_RESPONSES.get(language, DEMO_RESPONSES["en"])
    return lang_responses.get("default", DEMO_RESPONSES["en"]["default"])
