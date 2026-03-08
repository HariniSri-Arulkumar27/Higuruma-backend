"""
Rule-based legal detection service for common Indian legal situations.
Detects specific keywords and provides immediate, rule-based responses.
This layer runs BEFORE ML model queries for common scenarios.
"""

import re
import logging
from typing import Optional, Dict, List
from enum import Enum

logger = logging.getLogger(__name__)


class RuleType(Enum):
    """Types of legal rules"""
    SAFETY = "safety"
    DRIVING = "driving"
    DOMESTIC_VIOLENCE = "domestic_violence"
    FRAUD = "fraud"
    THEFT = "theft"
    CYBER_CRIME = "cyber_crime"
    PROPERTY_DISPUTE = "property_dispute"
    CORRUPTION = "corruption"
    DRUNK_DRIVING = "drunk_driving"
    HARASSMENT = "harassment"
    CHILD_LABOUR = "child_labour"
    DOWRY = "dowry"


class RuleResponse:
    """Structure for rule-based responses"""
    
    def __init__(self, text: str, rule_type: RuleType, ipc_sections: List[str], confidence: float = 0.95):
        self.text = text
        self.rule_type = rule_type
        self.ipc_sections = ipc_sections
        self.confidence = confidence
        self.is_triggered = True


class LegalRulesEngine:
    """Rule-based legal detection engine for common Indian legal scenarios"""
    
    def __init__(self):
        """Initialize the rules engine with all detection patterns"""
        self.rules = self._initialize_rules()
    
    def _initialize_rules(self) -> Dict:
        """Initialize all legal detection rules"""
        return {
            'safety': {
                'keywords': [
                    'murder', 'killing', 'someone attacking', 'attacker', 'attack',
                    'gun', 'knife', 'weapon', 'violent', 'violence', 'hit me',
                    'beat me', 'assault', 'emergency', 'help', 'save', 'danger',
                    'threat', 'threaten', 'scared', 'afraid'
                ],
                'min_matches': 1,
                'handler': self._handle_safety_situation
            },
            'driving': {
                'keywords_main': ['car', 'bike', 'vehicle', 'driving', 'drove', 'drive', 'motorbike', 'motorcycle'],
                'keywords_restriction': ['under 18', 'no license', 'without license', 'underage', 'minor'],
                'min_matches_main': 1,
                'min_matches_restriction': 1,
                'handler': self._handle_driving_law
            },
            'domestic_violence': {
                'keywords': [
                    'domestic violence', 'husband hitting', 'wife beating', 'spouse abuse',
                    'family violence', 'home abuse', 'beaten by', 'abused by',
                    'cruelty by husband', 'dowry death', 'domestic abuse'
                ],
                'min_matches': 1,
                'handler': self._handle_domestic_violence
            },
            'fraud': {
                'keywords': [
                    'fraud', 'scam', 'cheating', 'cheated', 'online fraud',
                    'fake', 'phishing', 'trick', 'tricked', 'money fraud',
                    'financial fraud', 'investment scam', 'pyramid scheme'
                ],
                'min_matches': 1,
                'handler': self._handle_fraud
            },
            'theft': {
                'keywords': [
                    'theft', 'stealing', 'stole', 'thief', 'stolen',
                    'robbed', 'robbery', 'burglary', 'took my', 'missing items'
                ],
                'min_matches': 1,
                'handler': self._handle_theft
            },
            'cyber_crime': {
                'keywords': [
                    'cyberbullying', 'cyber bullying', 'online harassment', 'trolling',
                    'harassment online', 'abusive messages', 'threatening messages',
                    'bad comments', 'defamation online', 'social media harassment'
                ],
                'min_matches': 1,
                'handler': self._handle_cyber_crime
            },
            'property_dispute': {
                'keywords': [
                    'property dispute', 'land dispute', 'boundary', 'ownership dispute',
                    'property rights', 'inheritance dispute', 'land fight',
                    'property sharing', 'land ownership'
                ],
                'min_matches': 1,
                'handler': self._handle_property_dispute
            },
            'corruption': {
                'keywords': [
                    'bribery', 'bribe', 'corruption', 'corrupt', 'blackmail',
                    'extortion', 'paying bribe', 'demanded bribe', 'public servant'
                ],
                'min_matches': 1,
                'handler': self._handle_corruption
            },
            'drunk_driving': {
                'keywords': ['drunk driving', 'drink driving', 'dui', 'alcohol driving',
                             'drinking and driving', 'drove drunk'],
                'min_matches': 1,
                'handler': self._handle_drunk_driving
            },
            'harassment': {
                'keywords': [
                    'eve teasing', 'teasing', 'harassment of women', 'street harassment',
                    'indecent remarks', 'eve teasing', 'unwanted comments',
                    'inappropriate behavior', 'obscene gestures'
                ],
                'min_matches': 1,
                'handler': self._handle_harassment
            },
            'child_labour': {
                'keywords': [
                    'child labour', 'child labor', 'child employment', 'child work',
                    'child working', 'kids working', 'children employed', 'minors working'
                ],
                'min_matches': 1,
                'handler': self._handle_child_labour
            },
            'dowry': {
                'keywords': [
                    'dowry', 'dowry harassment', 'dowry demand', 'dowry death',
                    'dowry torture', 'harassed for dowry', 'demanded dowry',
                    'dowry greed', 'dowry abuse'
                ],
                'min_matches': 1,
                'handler': self._handle_dowry
            }
        }
    
    def detect_rule(self, query: str) -> Optional[RuleResponse]:
        """
        Detect if query matches any legal rule.
        
        Args:
            query: User query string
            
        Returns:
            RuleResponse if rule is triggered, None otherwise
        """
        query_lower = query.lower()
        
        # Check specific rules with special logic first
        if self._check_driving_rule(query_lower):
            return self.rules['driving']['handler'](query_lower)
        
        # Check simple keyword rules
        for rule_name, rule_config in self.rules.items():
            if rule_name == 'driving':
                continue  # Already handled above
            
            keywords = rule_config.get('keywords', [])
            min_matches = rule_config.get('min_matches', 1)
            
            matches = sum(1 for keyword in keywords if keyword in query_lower)
            
            if matches >= min_matches:
                logger.info(f"Rule triggered: {rule_name} (matches: {matches})")
                return rule_config['handler'](query_lower)
        
        return None
    
    def _check_driving_rule(self, query_lower: str) -> bool:
        """Check if query triggers driving law rule"""
        driving_keywords = self.rules['driving']['keywords_main']
        restriction_keywords = self.rules['driving']['keywords_restriction']
        
        has_driving = any(kw in query_lower for kw in driving_keywords)
        has_restriction = any(kw in query_lower for kw in restriction_keywords)
        
        return has_driving and has_restriction
    
    # ======================== RULE HANDLERS ========================
    
    def _handle_safety_situation(self, query: str) -> RuleResponse:
        """Handle violent situations - PRIORITY"""
        response = (
            "🚨 **YOUR SAFETY IS THE FIRST PRIORITY**\n\n"
            "**Immediate Actions:**\n"
            "1. **MOVE TO A SAFE PLACE** immediately\n"
            "2. **CONTACT POLICE**: Call **100** (Police) or **112** (Emergency)\n"
            "3. **Inform trusted family members** or friends\n\n"
            "**Legal Protection Under IPC:**\n"
            "- **IPC Section 96-100** provides the **Right of Private Defence** against unlawful attacks\n"
            "- You have the right to defend yourself with **reasonable force** against direct threats\n"
            "- Self-defense is **NOT a crime** under Indian law when used appropriately\n\n"
            "**After Safety is Ensured:**\n"
            "- File an **FIR (First Information Report)** with local police\n"
            "- Keep records of injuries/damage (medical reports, photos)\n"
            "- Contact a lawyer for further legal action\n\n"
            "**Legal Info:** Sections 96-100 of IPC define the extent and limits of your defense.\n"
            "⚖️ **Always report to police and consult a lawyer immediately.**"
        )
        
        return RuleResponse(
            text=response,
            rule_type=RuleType.SAFETY,
            ipc_sections=['IPC 96', 'IPC 97', 'IPC 98', 'IPC 99', 'IPC 100'],
            confidence=0.99
        )
    
    def _handle_driving_law(self, query: str) -> RuleResponse:
        """Handle driving without license or underage driving"""
        response = (
            "🚗 **DRIVING WITHOUT LICENSE - ILLEGAL IN INDIA**\n\n"
            "**The Law:**\n"
            "- Driving **under 18 years of age** is **NOT allowed**\n"
            "- Driving **without a valid license** is **illegal**\n"
            "- Driving with an **expired license** is also a criminal offense\n\n"
            "**Relevant Laws:**\n"
            "- **Motor Vehicles Act, Section 3** - License mandatory to drive\n"
            "- **Motor Vehicles Act, Section 4** - Conditions for granting licenses\n"
            "- **Motor Vehicles Act, Section 181** - Penalties for driving without license\n\n"
            "**Penalties:**\n"
            "- **First offense**: Fine up to ₹5,000 and/or imprisonment up to 6 months\n"
            "- **Second offense (within 3 years)**: Fine up to ₹10,000 and/or 3 months imprisonment\n"
            "- Vehicle can be **seized** by authorities\n"
            "- Criminal record will be created\n\n"
            "**Best Practice:**\n"
            "1. Obtain a **Learner's License** first (age 16+)\n"
            "2. Complete minimum **30 days** waiting period\n"
            "3. Pass **driving test** and get permanent license\n"
            "4. Keep license updated (valid for 10 years)\n\n"
            "⚖️ Always carry your valid **driving license** while operating any vehicle."
        )
        
        return RuleResponse(
            text=response,
            rule_type=RuleType.DRIVING,
            ipc_sections=['Motor Vehicles Act Section 3', 'Motor Vehicles Act Section 4', 'Motor Vehicles Act Section 181'],
            confidence=0.95
        )
    
    def _handle_domestic_violence(self, query: str) -> RuleResponse:
        """Handle domestic violence cases"""
        response = (
            "🛡️ **DOMESTIC VIOLENCE - YOU HAVE LEGAL PROTECTION**\n\n"
            "**If You're Being Abused:**\n"
            "1. **Move to safety** immediately\n"
            "2. **Call police** (100) or women helpline (1091)\n"
            "3. Seek **medical help** if injured (keep records)\n\n"
            "**Legal Protection Acts:**\n"
            "- **Protection of Women from Domestic Violence Act, 2005** (Main Protection)\n"
            "- Provides **protection orders** against abusive family members\n"
            "- Grants **right to residence** in shared household\n"
            "- Provides **maintenance**, compensation, and custody rights\n"
            "- **Non-bailable offense** - police can arrest without warrant\n\n"
            "**Relevant IPC Sections:**\n"
            "- **IPC 498A** - Cruelty by husband/family (imprisonment up to 3 years)\n"
            "- **IPC 304B** - Dowry death (imprisonment up to 7 years)\n"
            "- **IPC 406** - Criminal breach of trust\n"
            "- **IPC 324** - Causing hurt\n"
            "- **IPC 307** - Attempt to murder\n\n"
            "**Your Rights:**\n"
            "✓ Right to legal assistance (free legal aid available)\n"
            "✓ Right to residence in shared household\n"
            "✓ Right to maintenance for you and children\n"
            "✓ Right to custody of children\n"
            "✓ Right to compensation for injuries\n\n"
            "**Next Steps:**\n"
            "1. Contact **legal aid office** in your district\n"
            "2. File for **protection order** under DVC Act\n"
            "3. Consider **FIR** if physical abuse is involved\n"
            "4. Keep **evidence** - medical reports, photos, messages\n\n"
            "📞 **Women's Helpline: 1091** (24/7 free assistance)\n"
            "⚖️ **Consult a lawyer specializing in family law immediately.**"
        )
        
        return RuleResponse(
            text=response,
            rule_type=RuleType.DOMESTIC_VIOLENCE,
            ipc_sections=['Protection of Women from Domestic Violence Act 2005', 'IPC 498A', 'IPC 304B'],
            confidence=0.95
        )
    
    def _handle_fraud(self, query: str) -> RuleResponse:
        """Handle fraud/scam cases"""
        response = (
            "🚨 **FRAUD / SCAM - CRIMINAL OFFENSE IN INDIA**\n\n"
            "**If You've Been Scammed:**\n"
            "1. **Stop all transactions** immediately\n"
            "2. **Report to police** (file FIR) - cyber crime if online\n"
            "3. **Block account** if bank/payment involved\n"
            "4. **Contact bank** to reverse transactions if possible\n\n"
            "**Relevant Laws:**\n"
            "- **IPC Section 420** - Cheating and deception\n"
            "  - Imprisonment up to **7 years** and fine\n"
            "  - Applies to financial fraud, investment scams, fake products\n\n"
            "- **IT Act Section 66** - Computer fraud\n"
            "  - Imprisonment up to **3 years** and fine (fine may extend to ₹5,00,000)\n"
            "  - Applies to online scams, phishing, malware\n\n"
            "- **IT Act Section 66C** - Identity theft\n"
            "  - Imprisonment up to **3 years** and fine up to ₹1,00,000\n\n"
            "- **IT Act Section 66D** - Cheating by impersonation\n"
            "  - Imprisonment up to **3 years** and fine up to ₹1,00,000\n\n"
            "**What Police Can Do:**\n"
            "✓ Register FIR under cybercrime\n"
            "✓ Initiate investigation and recover funds\n"
            "✓ Freeze suspect's bank accounts\n"
            "✓ Track digital transactions\n"
            "✓ Arrest and prosecute offenders\n\n"
            "**Protect Yourself:**\n"
            "• Never share OTP, bank details, or passwords\n"
            "• Verify bank/company before transferring money\n"
            "• Use secure payment methods (UPI, credit card)\n"
            "• Be cautious of too-good-to-be-true offers\n\n"
            "📧 **Report Online Fraud:** cybercrime.gov.in (official portal)\n"
            "⚖️ **File FIR with cyber police immediately.**"
        )
        
        return RuleResponse(
            text=response,
            rule_type=RuleType.FRAUD,
            ipc_sections=['IPC 420', 'IT Act Section 66', 'IT Act Section 66C', 'IT Act Section 66D'],
            confidence=0.95
        )
    
    def _handle_theft(self, query: str) -> RuleResponse:
        """Handle theft/stealing cases"""
        response = (
            "🔓 **THEFT / STEALING - CRIMINAL OFFENSE**\n\n"
            "**If Your Property Was Stolen:**\n"
            "1. **File a police complaint (FIR)** immediately\n"
            "2. **Document items** stolen (with photos if possible)\n"
            "3. Note **value and purchase date** of items\n"
            "4. Provide details to assist investigation\n\n"
            "**Relevant IPC Sections:**\n"
            "- **IPC Section 378** - Theft definition\n"
            "  - Dishonest taking of movable property without consent\n"
            "  - Punishment: Imprisonment up to **3 years** and/or fine up to ₹500\n\n"
            "- **IPC Section 379** - Definition and punishment of theft\n"
            "  - First offense: Up to **3 years** imprisonment and/or ₹500 fine\n"
            "  - Habitual offenders: Can face enhanced punishment\n\n"
            "- **IPC Section 380** - Theft in dwelling house\n"
            "  - Punishment: **Imprisonment up to 7 years** and/or fine up to ₹1,000\n\n"
            "- **IPC Section 381** - Theft by public servant\n"
            "  - Punishment: **Imprisonment up to 7 years** and/or fine\n\n"
            "- **IPC Section 392** - Punishment for dacoity (organized theft)\n"
            "  - Imprisonment of **7-10 years** with fine\n\n"
            "**Filing an FIR:**\n"
            "1. Go to nearest police station\n"
            "2. Provide **detailed description**\n"
            "3. Get **FIR number** and copy\n"
            "4. Keep for insurance and legal purposes\n"
            "5. Police will investigate and track stolen items\n\n"
            "**Insurance Claim:**\n"
            "✓ Inform your insurance company\n"
            "✓ Provide FIR copy and itemized loss statement\n"
            "✓ File claim within specified timeframe\n\n"
            "⚖️ **File FIR with police to recover stolen property.**"
        )
        
        return RuleResponse(
            text=response,
            rule_type=RuleType.THEFT,
            ipc_sections=['IPC 378', 'IPC 379', 'IPC 380', 'IPC 381', 'IPC 392'],
            confidence=0.95
        )
    
    def _handle_cyber_crime(self, query: str) -> RuleResponse:
        """Handle cyberbullying and online harassment"""
        response = (
            "💻 **CYBERBULLYING / ONLINE HARASSMENT - CRIMINAL OFFENSE**\n\n"
            "**If You're Being Harassed Online:**\n"
            "1. **Document everything** - take screenshots\n"
            "2. **Block the harasser** on all platforms\n"
            "3. **Report to social media platform** (Facebook, Instagram, Twitter)\n"
            "4. **File cyber complaint** with cybercrime police\n\n"
            "**Relevant Laws:**\n"
            "- **IT Act Section 66A** - Sending objectionable messages\n"
            "  - Punishment: **Imprisonment up to 3 years** and/or fine up to ₹5,00,000\n"
            "  - Applies to abusive/threatening messages or comments\n\n"
            "- **IT Act Section 66D** - Cheating by impersonation\n"
            "  - Imprisonment up to **3 years** and fine\n"
            "  - If harasser is using fake profile to impersonate\n\n"
            "- **IPC Section 504** - Intentional insult provoking breach of peace\n"
            "  - Imprisonment up to **2 years** and/or fine up to ₹1,000\n\n"
            "- **IPC Section 506** - Criminal intimidation\n"
            "  - Imprisonment up to **2 years** and/or fine\n"
            "  - If threats are involved\n\n"
            "- **IPC Section 509** - Word, gesture or act intended to insult modesty\n"
            "  - Up to **3 years** imprisonment and/or fine\n"
            "  - Harassment of women and sensitive content\n\n"
            "**Digital Evidence:**\n"
            "✓ Copy URLs of harassing posts\n"
            "✓ Screenshot messages (with timestamps if possible)\n"
            "✓ Record harasser's username/profile\n"
            "✓ Note exact dates and times of incidents\n\n"
            "**Filing Complaint:**\n"
            "1. Visit cybercrime.gov.in (official reporting portal)\n"
            "2. Or file FIR at cyber crime police station\n"
            "3. Provide all evidence and documentation\n\n"
            "📧 **Report to cybercrime.gov.in**\n"
            "⚖️ **Harassment is criminal - file police report immediately.**"
        )
        
        return RuleResponse(
            text=response,
            rule_type=RuleType.CYBER_CRIME,
            ipc_sections=['IT Act Section 66A', 'IT Act Section 66D', 'IPC 504', 'IPC 506', 'IPC 509'],
            confidence=0.95
        )
    
    def _handle_property_dispute(self, query: str) -> RuleResponse:
        """Handle property disputes"""
        response = (
            "🏠 **PROPERTY DISPUTE - CIVIL LAW MATTER**\n\n"
            "**Types of Property Disputes:**\n"
            "- Boundary disputes\n"
            "- Ownership conflicts\n"
            "- Inheritance/succession issues\n"
            "- Tenant vs landlord disputes\n"
            "- Co-ownership conflicts\n"
            "- Encroachment cases\n\n"
            "**Legal Process:**\n"
            "1. **Try negotiation and settlement** first (saves time and money)\n"
            "2. **Collect documents** - deeds, sale agreements, tax receipts\n"
            "3. **Get property survey** done (if boundary issue)\n"
            "4. **File civil suit** in District Court if settlement fails\n\n"
            "**Relevant Laws:**\n"
            "- **Transfer of Property Act, 1882** - Property transfers and disputes\n"
            "- **Indian Succession Act, 1925** - Inheritance matters\n"
            "- **Land Acquisition Act** - If government acquisition involved\n"
            "- **Partition Act** - For dividing ancestral property\n"
            "- **Maintenance and Welfare Act** - Tenant-landlord disputes\n\n"
            "**Documentation Needed:**\n"
            "✓ Original property deed/title\n"
            "✓ Sale agreements\n"
            "✓ Tax payment receipts\n"
            "✓ Boundary or survey documents\n"
            "✓ Photos/evidence of disputed area\n"
            "✓ Witness statements if applicable\n\n"
            "**First Steps:**\n"
            "1. Send **legal notice** to other party (through lawyer)\n"
            "2. Attempt **out-of-court settlement** (ADR/mediation)\n"
            "3. If failed, file civil suit in District Court\n"
            "4. Cases typically take 2-5 years\n\n"
            "**Costs to Consider:**\n"
            "- Lawyer fees\n"
            "- Court filing fees (depends on property value)\n"
            "- Stamp duty for registration\n"
            "- Survey and documentation costs\n\n"
            "⚖️ **Consult a property lawyer for legal advice.**\n"
            "📞 **Legal aid available for economically weaker sections.**"
        )
        
        return RuleResponse(
            text=response,
            rule_type=RuleType.PROPERTY_DISPUTE,
            ipc_sections=['Transfer of Property Act 1882', 'Indian Succession Act 1925', 'Partition Act'],
            confidence=0.90
        )
    
    def _handle_corruption(self, query: str) -> RuleResponse:
        """Handle bribery and corruption"""
        response = (
            "⚖️ **BRIBERY / CORRUPTION - SERIOUS CRIMINAL OFFENSE**\n\n"
            "**Bribery is Illegal - Let Me Be Clear:**\n"
            "- Offering or giving a **bribe to public servant** is a crime\n"
            "- Demanding or receiving a **bribe** (by public servant) is a crime\n"
            "- Both parties can face **severe punishment**\n\n"
            "**Relevant Laws:**\n"
            "- **Prevention of Corruption Act, 1988** (Main Anti-Corruption Law)\n"
            "  - Applies to public servants, government employees, officials\n"
            "  - **IPC Section 161** - Public servant demanding bribe\n"
            "    Imprisonment: **Up to 7 years** and fine\n\n"
            "  - **IPC Section 164** - person offering bribe to public servant\n"
            "    Imprisonment: **Up to 7 years** and fine\n\n"
            "  - **IPC Section 165** - Public servant obtaining illegal gratification\n"
            "    Imprisonment: **Up to 7 years** and fine\n\n"
            "- **IPC Section 384** - Extortion (demanding money with threats)\n"
            "  - Punishment: **Imprisonment up to 3 years**\n\n"
            "**What Counts as Bribery:**\n"
            "✗ Offering money to get license/permission faster\n"
            "✗ Giving gifts to police, officials, or government employees\n"
            "✗ Paying for favorable treatment in any government matter\n"
            "✗ Offering anything of value for illegal favor\n\n"
            "**If You're Being Extorted:**\n"
            "1. **DO NOT PAY** (if safe to refuse)\n"
            "2. **Report immediately** to police or CBI\n"
            "3. Document **all activities** - dates, names, amounts\n"
            "4. File FIR against corrupt official\n\n"
            "**Complaints Against Corruption:**\n"
            "📧 **CBI Anti-Corruption Division** - diptizenscell.cbi@nic.in\n"
            "📞 **Anti-Corruption Bureau** (State dependent)\n"
            "📝 **Local police complaint** with all evidence\n\n"
            "**Protection for Whistleblowers:**\n"
            "✓ Anti-corruption agencies protect informants\n"
            "✓ Your identity can be confidential\n"
            "✓ Legal protection against retaliation\n\n"
            "⚠️ **NEVER offer bribes - it's a serious crime.**\n"
            "🚨 **If being extorted, report immediately to police/CBI.**"
        )
        
        return RuleResponse(
            text=response,
            rule_type=RuleType.CORRUPTION,
            ipc_sections=['Prevention of Corruption Act 1988', 'IPC 161', 'IPC 164', 'IPC 165', 'IPC 384'],
            confidence=0.95
        )
    
    def _handle_drunk_driving(self, query: str) -> RuleResponse:
        """Handle drunk driving offenses"""
        response = (
            "🚗 **DRUNK DRIVING - SERIOUS CRIMINAL OFFENSE**\n\n"
            "**Drunk Driving is Illegal & Dangerous:**\n"
            "- Driving while intoxicated is a **criminal offense** in India\n"
            "- Can result in **death/injury** causing criminal liability\n"
            "- Automatic **license suspension** and hefty fines\n\n"
            "**Relevant Laws:**\n"
            "- **Motor Vehicles Act, Section 185** - Driving under influence\n"
            "  - **First offense**: Fine up to ₹10,000 and/or **6 months imprisonment**\n"
            "  - **License suspension: 6 months** (minimum)\n"
            "  - **Second offense (within 3 years)**: Fine up to ₹15,000 and/or **2 years imprisonment**\n"
            "  - **License suspension: 1 year** (permanent confiscation possible)\n\n"
            "- **IPC Section 304A** - Death by rashness/negligence\n"
            "  - If drunk driving causes **death/serious injury**\n"
            "  - Imprisonment: **Up to 6 months** and/or fine up to ₹500\n\n"
            "- **IPC Section 337-338** - Causing hurt\n"
            "  - If injuries result from drunk driving\n"
            "  - Imprisonment: **Up to 6 months** and/or fine\n\n"
            "**Blood Alcohol Testing:**\n"
            "✓ Police conduct breath test (Breathalyzer)\n"
            "✓ BAC limit: **30 mg/100 ml of blood** in India\n"
            "✓ Refuse test = automatic penalty\n"
            "✓ Test results admissible in court\n\n"
            "**Penalties & Consequences:**\n"
            "• Hefty fines (₹10,000-₹15,000+)\n"
            "• Criminal record created\n"
            "• License suspension (6 months to 1 year)\n"
            "• Possible jail time\n"
            "• Vehicle impounded\n"
            "• Insurance may be cancelled\n"
            "• Employment impact (especially government jobs)\n"
            "• Difficulty getting loans/credit\n\n"
            "**What You Should Do:**\n"
            "✓ **Never drive after drinking** - ANY amount is risky\n"
            "✓ Use taxi/cab services when intoxicated\n"
            "✓ Use ride-sharing apps (Uber, Ola)\n"
            "✓ Ask friend to drive if you drink\n"
            "✓ Use designated driver services\n\n"
            "**If Caught:**\n"
            "- Cooperate with police\n"
            "- You have right to refuse initial test (but higher penalty)\n"
            "- Consult lawyer immediately\n"
            "- Don't admit guilt without lawyer\n\n"
            "🚨 **Drunk driving can kill - yours or someone else's life.**\n"
            "⚖️ **The law is strict. Don't drive after drinking.**"
        )
        
        return RuleResponse(
            text=response,
            rule_type=RuleType.DRUNK_DRIVING,
            ipc_sections=['Motor Vehicles Act Section 185', 'IPC 304A', 'IPC 337', 'IPC 338'],
            confidence=0.95
        )
    
    def _handle_harassment(self, query: str) -> RuleResponse:
        """Handle eve teasing and harassment of women"""
        response = (
            "🛡️ **EVE TEASING / HARASSMENT OF WOMEN - CRIMINAL OFFENSE**\n\n"
            "**If You're Being Harassed:**\n"
            "1. **Speak up immediately** - don't stay silent\n"
            "2. **Report to police** (file FIR)\n"
            "3. **Tell trusted adults** - family, school, workplace\n"
            "4. **Document incidents** - dates, locations, witnesses\n"
            "5. **Use public spaces** when possible - strength in numbers\n\n"
            "**Relevant Laws:**\n"
            "- **IPC Section 354** - Outraging modesty of a woman\n"
            "  - Includes inappropriate touching, eve teasing, lewd comments\n"
            "  - Punishment: Imprisonment up to **3 years** and/or fine up to ₹2,000\n\n"
            "- **IPC Section 509** - Word, gesture or act to insult woman's modesty\n"
            "  - Catcalls, obscene remarks, inappropriate gestures\n"
            "  - Punishment: Imprisonment up to **3 years** and/or fine up to ₹2,000\n"
            "  - Can be filed as **non-bailable offense**\n\n"
            "- **IPC Section 294** - Obscene acts in public\n"
            "  - Indecent exposure, lewd behavior in public\n"
            "  - Imprisonment: **Up to 3 months** and/or fine up to ₹250\n\n"
            "- **IPC Section 323** - Causing hurt\n"
            "  - If physical harassment\n"
            "  - Imprisonment: **Up to 1 year** and/or fine up to ₹250\n\n"
            "**What Counts as Eve Teasing:**\n"
            "✗ Catcalls and inappropriate comments\n"
            "✗ Staring, following, or blocking your path\n"
            "✗ Obscene gestures or remarks\n"
            "✗ Unwanted touching\n"
            "✗ Photos/videos without consent\n\n"
            "**Your Rights:**\n"
            "✓ Right to safe public spaces\n"
            "✓ Right to file police complaint\n"
            "✓ Right to confidential investigation\n"
            "✓ Right to compensation if harassed\n"
            "✓ Right to restraining order against harasser\n\n"
            "**What Police Can Do:**\n"
            "✓ Register FIR\n"
            "✓ Investigate and arrest harasser\n"
            "✓ Provide protection if needed\n"
            "✓ File case under relevant IPC sections\n"
            "✓ Secure conviction and punishment\n\n"
            "**Self-Defense Tips:**\n"
            "• Wear clothes that make YOU comfortable\n"
            "• Trust your instincts\n"
            "• Be assertive and loud if needed\n"
            "• Move to well-lit, crowded areas\n"
            "• Carry whistle/safety device\n"
            "• Share location with trusted person\n\n"
            "📞 **Women's Helpline: 1091** (24/7, call/SMS free)\n"
            "📞 **Police: 100** (emergency)\n"
            "⚖️ **Report harassment - don't suffer in silence.**"
        )
        
        return RuleResponse(
            text=response,
            rule_type=RuleType.HARASSMENT,
            ipc_sections=['IPC 354', 'IPC 509', 'IPC 294', 'IPC 323'],
            confidence=0.95
        )
    
    def _handle_child_labour(self, query: str) -> RuleResponse:
        """Handle child labour cases"""
        response = (
            "👧 **CHILD LABOUR - SERIOUS VIOLATION & CRIME**\n\n"
            "**Child Labour is Illegal in India:**\n"
            "- Employing children below **18 years** is a criminal offense\n"
            "- Forcing children to work violates their **fundamental rights**\n"
            "- Children deserve **education, not exploitation**\n\n"
            "**Relevant Laws:**\n"
            "- **Child Labour (Prohibition and Regulation) Act, 2016** (Main Act)\n"
            "  - Minimum working age: Depends on type of work\n"
            "  - **Below 14**: Prohibited from ALL forms of child labour\n"
            "  - **14-18**: Restricted to light work only (non-hazardous)\n"
            "  - **Penalties for employers**: ₹20,000-₹1,00,000 fine and/or **imprisonment up to 3 years**\n\n"
            "- **IPC Section 372** - Selling children for purposes of employment\n"
            "  - Punishment: **Imprisonment up to 10 years** and/or fine\n\n"
            "- **IPC Section 373** - Buying children for employment\n"
            "  - Punishment: **Imprisonment up to 10 years** and/or fine\n\n"
            "- **IPC Section 374** - Compelling child to work\n"
            "  - Forcing or compelling child labor\n"
            "  - Punishment: **Imprisonment up to 10 years** and/or fine\n\n"
            "- **Juvenile Justice Act, 2015** - Protects child victims\n"
            "  - Child workers are victims, not criminals\n"
            "  - Rehabilitation and education support provided\n\n"
            "**Prohibited Child Labour:**\n"
            "✗ Mining, quarrying, construction\n"
            "✗ Manufacturing hazardous chemicals\n"
            "✗ Domestic workers in hazardous conditions\n"
            "✗ Begging, bonded labor\n"
            "✗ Agricultural work in hazardous conditions\n"
            "✗ Any work endangering physical/mental health\n\n"
            "**If You Know of Child Labour:**\n"
            "1. **Report immediately** to police (100)\n"
            "2. Contact **National Commission for Protection of Child Rights**\n"
            "3. Inform **local labor department** or district magistrate\n"
            "4. Report to **NGOs** working on child welfare\n\n"
            "**Rights of Child Workers:**\n"
            "✓ Right to education (free schooling till age 14)\n"
            "✓ Right to rehabilitation\n"
            "✓ Right to legal representation\n"
            "✓ Right to compensation\n"
            "✓ Right to skill development training\n"
            "✓ Right to medical support\n\n"
            "**Support Available:**\n"
            "• Free legal aid\n"
            "• Shelter and rehabilitation\n"
            "• Educational opportunities\n"
            "• Medical care\n"
            "• Vocational training\n\n"
            "📞 **National Child Helpline: 1098** (24/7, free call)\n"
            "📧 **NCPCR Complaints: complaints@ncpcr.gov.in**\n"
            "⚖️ **Child labour is crime - report and protect children.**"
        )
        
        return RuleResponse(
            text=response,
            rule_type=RuleType.CHILD_LABOUR,
            ipc_sections=['Child Labour Act 2016', 'IPC 372', 'IPC 373', 'IPC 374', 'Juvenile Justice Act 2015'],
            confidence=0.95
        )
    
    def _handle_dowry(self, query: str) -> RuleResponse:
        """Handle dowry harassment and abuse"""
        response = (
            "💰 **DOWRY HARASSMENT - SERIOUS CRIMINAL OFFENSE**\n\n"
            "**Dowry is Illegal in India - This is Important:**\n"
            "- Demanding dowry is a **criminal offense**\n"
            "- Women are **entitled to do-nothing-in-return property rights**\n"
            "- Dowry harassment can escalate to violence or even death\n\n"
            "**Relevant Laws:**\n"
            "- **Dowry Prohibition Act, 1961** (Main Anti-Dowry Law)\n"
            "  - Prohibits taking, demanding, or giving dowry\n"
            "  - Applies to BOTH giving and taking\n"
            "  - **Penalties**: Imprisonment up to **6 months** and/or fine up to ₹5,000\n"
            "  - For demanding: Up to **2 years** imprisonment and/or fine up to ₹10,000\n\n"
            "- **IPC Section 498A** - Cruelty by husband/family members\n"
            "  - Includes dowry-related cruelty, harassment, torture\n"
            "  - **Non-bailable offense** - police can arrest without warrant\n"
            "  - Punishment: **Imprisonment up to 3 years** and/or fine up to ₹1,000\n\n"
            "- **IPC Section 304B** - Dowry death\n"
            "  - If wife dies under suspicious circumstances within 7 years of marriage\n"
            "  - When dowry demand is the cause\n"
            "  - Punishment: **Imprisonment up to 7 years** and/or fine up to ₹20,000\n\n"
            "- **IPC Section 406 & 420** - Criminal breach of trust/cheating\n"
            "  - If dowry property is misappropriated\n"
            "  - Punishment: Up to 3-7 years imprisonment\n\n"
            "**What Counts as Dowry Harassment:**\n"
            "✗ Demanding money/gifts after marriage\n"
            "✗ Threatening separation or divorce for dowry\n"
            "✗ Beating or torturing wife for dowry\n"
            "✗ Forcing wife to work for money\n"
            "✗ In-laws pressuring for valuables/cash\n"
            "✗ Threatening violence if dowry not given\n\n"
            "**If You're Being Harassed for Dowry:**\n"
            "1. **Move to a safe place** (parent's house, women's shelter)\n"
            "2. **File FIR** under IPC 498A & Dowry Prohibition Act\n"
            "3. **Keep evidence**: Messages, threatening calls, injury photos\n"
            "4. **Contact police** immediately if violence is involved\n"
            "5. **Seek legal aid** - free lawyer available\n\n"
            "**Police Actions Against Dowry:**\n"
            "✓ Register FIR under multiple IPC sections\n"
            "✓ Arrest husband/in-laws involved\n"
            "✓ Provide protection if threatened\n"
            "✓ Recover dowry property if demanded\n"
            "✓ Mediation or prosecution as needed\n\n"
            "**Your Legal Rights:**\n"
            "✓ Right to live without harassment\n"
            "✓ Right to keep marriage gifts\n"
            "✓ Right to economic independence\n"
            "✓ Right to custody of children\n"
            "✓ Right to maintenance from husband\n"
            "✓ Right to inheritance\n\n"
            "**Next Steps:**\n"
            "1. Contact nearest **Women's Police Station**\n"
            "2. Apply for **legal aid** (free lawyer)\n"
            "3. File FIR with detailed complaints\n"
            "4. Seek Protection Order from court\n"
            "5. Apply for maintenance and compensation\n\n"
            "📞 **Women's Helpline: 1091** (24/7, free, confidential)\n"
            "📞 **Police Emergency: 100**\n"
            "⚖️ **Dowry is illegal - report immediately and get help.**"
        )
        
        return RuleResponse(
            text=response,
            rule_type=RuleType.DOWRY,
            ipc_sections=['Dowry Prohibition Act 1961', 'IPC 498A', 'IPC 304B', 'IPC 406', 'IPC 420'],
            confidence=0.95
        )


# Singleton instance
_rules_engine = None


def get_legal_rules_engine() -> LegalRulesEngine:
    """Get or create singleton instance of legal rules engine"""
    global _rules_engine
    if _rules_engine is None:
        _rules_engine = LegalRulesEngine()
    return _rules_engine
