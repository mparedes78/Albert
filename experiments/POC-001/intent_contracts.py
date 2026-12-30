"""Versioned contracts and request-state helpers; no model or agent calls."""
from dataclasses import dataclass
import re

from albert import Intent, normalize
from intent_engine import safe_query

CONTRACT_VERSION = 2
MEDIA_QUESTION = "Puedo buscar en YouTube, no iniciar la reproducción. ¿Qué artista, género o canción querés buscar?"
_MISSING = object()


@dataclass(frozen=True)
class ParameterSpec:
    name: str
    value_type: type = str
    required: bool = True
    default: object = _MISSING
    question: str = ""
    validator: object = None
    parse_answer: object = None
    max_length: int = 512
    choices: tuple = ()
    evidence_value: object = None

    def wire_schema(self):
        """Declarative transport constraints; custom validators remain local."""
        schema={"type":{str:"string",int:"integer",bool:"boolean"}[self.value_type]}
        if self.value_type is str:
            schema.update(minLength=1,maxLength=self.max_length)
        if self.choices:
            schema["enum"]=list(self.choices)
        return schema

    def validate(self, value):
        if type(value) is not self.value_type:
            raise ValueError("invalid parameter type: " + self.name)
        if isinstance(value, str) and (not value.strip() or len(value)>self.max_length or
                                      not all(c.isprintable() for c in value)):
            raise ValueError("invalid parameter text: " + self.name)
        if self.choices and value not in self.choices:
            raise ValueError("invalid parameter choice: " + self.name)
        if self.validator is not None and not self.validator(value):
            raise ValueError("invalid parameter value: " + self.name)
        return value


@dataclass(frozen=True)
class IntentContract:
    domain: str
    parameters: tuple[ParameterSpec, ...] = ()

    def __post_init__(self):
        names=tuple(p.name for p in self.parameters)
        if len(set(names))!=len(names) or any(not re.fullmatch(r"[a-z][a-z0-9_]*",n) for n in names):
            raise ValueError("invalid parameter registry")
        for p in self.parameters:
            if p.value_type not in (str,int,bool):
                raise ValueError("unsupported parameter type")
            if type(p.max_length) is not int or not 1<=p.max_length<=512:
                raise ValueError("invalid parameter length limit")
            if p.required and p.default is _MISSING and not p.question:
                raise ValueError("required parameter needs a clarification")
            for choice in p.choices:
                p.validate(choice)
            if p.default is not _MISSING:
                p.validate(p.default)

    @property
    def required(self):
        return tuple(p.name for p in self.parameters if p.required)

    @property
    def question(self):
        # Backward-compatible view for existing single-slot callers.
        return next((p.question for p in self.parameters if p.required),"")

    def missing(self, parameters):
        return tuple(p.name for p in self.parameters
                     if p.required and p.default is _MISSING and p.name not in parameters)


@dataclass(frozen=True)
class Resolution:
    intent: str
    values: tuple
    missing: tuple[str, ...]
    question: str = ""

    @property
    def parameters(self):
        return dict(self.values)

    @property
    def complete(self):
        return not self.missing


class IntentResolver:
    """Registry-driven structural resolution, never authorization or execution."""
    def __init__(self, contracts):
        self._contracts=dict(contracts)
        if "unrecognized" in self._contracts:
            raise ValueError("reserved non-action intent")

    def resolve(self, intent, parameters):
        if not isinstance(intent,str) or intent not in self._contracts:
            raise ValueError("unknown intent")
        if not isinstance(parameters,dict):
            raise ValueError("parameters must be an object")
        contract=self._contracts[intent]
        specs={p.name:p for p in contract.parameters}
        if set(parameters)-set(specs):
            raise ValueError("unknown parameter")
        values={name:specs[name].validate(value) for name,value in parameters.items()}
        for spec in contract.parameters:
            if spec.name not in values and spec.default is not _MISSING:
                values[spec.name]=spec.validate(spec.default)
        missing=contract.missing(values)
        question=specs[missing[0]].question if missing else ""
        return Resolution(intent,tuple(values.items()),missing,question)

    def fill_next(self, state, answer):
        state=self.resolve(state.intent,state.parameters)
        if state.complete:
            raise ValueError("no missing parameter")
        spec=next(p for p in self._contracts[state.intent].parameters if p.name==state.missing[0])
        if not isinstance(answer,str) or not answer.strip():
            raise ValueError("invalid answer")
        if spec.parse_answer is None:
            raise ValueError("literal answer parsing not configured")
        value=spec.parse_answer(answer)
        return self.resolve(state.intent,{**state.parameters,spec.name:value})

    def correct(self, state, answer):
        """Replace a registered slot by name, or the sole required slot.

        Syntax after the correction marker: literal or name: literal.
        Parsers and validators are properties of the slot, not the intent ID.
        """
        state=self.resolve(state.intent,state.parameters)
        if not isinstance(answer,str) or not answer.strip():
            raise ValueError("invalid correction")
        specs=self._contracts[state.intent].parameters
        name, separator, literal=answer.partition(":")
        if separator:
            choices=[p for p in specs if p.name==name.strip()]
        else:
            choices=[p for p in specs if p.required]
            literal=answer
        if len(choices)!=1 or choices[0].parse_answer is None:
            raise ValueError("ambiguous correction")
        spec=choices[0]
        return self.resolve(state.intent,{**state.parameters,spec.name:spec.parse_answer(literal.strip())})

    def bind_evidence(self,state,evidence):
        """Bind locally extractable slots to user evidence, not model guesses."""
        values=state.parameters
        for spec in self._contracts[state.intent].parameters:
            if spec.evidence_value is not None:
                values[spec.name]=spec.validate(spec.evidence_value(evidence))
        return self.resolve(state.intent,values)

    def transport_parameters(self,state):
        """Only non-default parameters outside the historical query slot."""
        specs={p.name:p for p in self._contracts[state.intent].parameters}
        return tuple((name,value) for name,value in sorted(state.parameters.items())
                     if name!="query" and (specs[name].default is _MISSING or value!=specs[name].default))

    def legacy_projection_allowed(self,state):
        specs={p.name:p for p in self._contracts[state.intent].parameters}
        return all(name=="query" or specs[name].evidence_value is not None
                   for name in state.parameters)

    def output_schema(self):
        """Generate a discriminated union of complete or partial wire intents.

        Missing required action slots MUST remain legal on the wire so the
        application can ask for clarification rather than inventing values.
        Each branch has exactly the registered parameter names and types.
        """
        branches=[]
        for intent,contract in (*self._contracts.items(),("unrecognized",IntentContract("non-action"))):
            branches.append({
                "type":"object",
                "properties":{
                    "intent":{"type":"string","enum":[intent]},
                    "parameters":{"type":"object",
                        "properties":{p.name:p.wire_schema() for p in contract.parameters},
                        "additionalProperties":False}
                },
                "required":["intent","parameters"],
                "additionalProperties":False,
            })
        return {"anyOf":branches}

    def valid_v2_record(self, record):
        """Report strict v2 contract validity, independent of compatibility."""
        if not isinstance(record,dict) or set(record)!={"intent","parameters"}:
            return False
        if record["intent"]=="unrecognized":
            return isinstance(record["parameters"],dict) and not record["parameters"]
        try:
            self.resolve(record["intent"],record["parameters"])
        except ValueError:
            return False
        return True

    def prompt_contracts(self):
        lines=[]
        for intent,contract in self._contracts.items():
            fields=", ".join(p.name+":"+p.value_type.__name__+
                (" required" if p.required else " optional")+
                (" choices="+"|".join(map(str,p.choices)) if p.choices else "") for p in contract.parameters)
            lines.append(intent+": {"+fields+"}")
        return "\n".join(lines)


# Domain-specific literal extraction is registered as a parameter policy,
# not embedded in the generic resolver.
NON_CHOICE=frozenset({"eso","esa","ese","aquello","anterior","sugeriste","primera","primero","ultima",
    "ultimo","si","no","dale","gracias","hola","albert","musica","cancion","canciones",
    "youtube","quiero","reproduci","reproducir","reproduce","escuchar","escuchame",
    "busca","buscame","buscar","poneme","pone","que","como","cuando","donde","cuanto",
    "cuanta","es","cancelar","cancela","salir","reintentar","confirmo","confirmar",
    "cerra","cerrar","abri","abrir","enciende","prende","apaga","dame","decime",
    "dime","mostrame","consulta","consultame","ayudame","necesito","podes","podrias"})


def parse_media_answer(raw):
    query=raw.strip().strip(" .!")
    words=normalize(query).split()
    if "?" in raw or "¿" in raw or not 1<=len(words)<=6 or set(words)&NON_CHOICE or not safe_query(query):
        raise ValueError("not a literal media choice")
    return query


MARKET_CHOICES=("all","official","blue","mep")

def market_from_evidence(evidence):
    """Public quote selection; a missing selection means all supported rates."""
    words=set(normalize(evidence).split())
    if words & {"cripto","crypto","ccl","tarjeta","mayorista","turista","solidario","austral"}:
        raise ValueError("unsupported exchange market")
    found=[market for market,aliases in (("official",{"oficial"}),("blue",{"blue"}),("mep",{"mep","bolsa"})) if words & aliases]
    if len(found)>1:
        if len(found)==3:
            return "all"
        raise ValueError("multiple exchange markets")
    return found[0] if found else "all"


CONTRACTS = {
    Intent.HARDWARE: IntentContract("hardware"),
    Intent.EXCHANGE_RATE: IntentContract("exchange",(
        ParameterSpec("market",required=False,default="all",choices=MARKET_CHOICES,
                      evidence_value=market_from_evidence,max_length=8),)),
    Intent.PUBLIC_MUSIC: IntentContract("media"),
    Intent.MEDIA_OPEN_YOUTUBE: IntentContract("media"),
    Intent.MEDIA_SEARCH: IntentContract("media", (
        ParameterSpec("query",question=MEDIA_QUESTION,validator=safe_query,
                      parse_answer=parse_media_answer,max_length=100),)),
}
RESOLVER=IntentResolver({intent.value:contract for intent,contract in CONTRACTS.items()})


DOMAIN_TERMS = {
    "hardware": {"memoria", "ram", "vram", "gpu", "hardware"},
    "exchange": {"dolar", "dolares", "cotizacion", "mep", "blue"},
    "media": {"youtube", "musica", "cancion", "canciones", "poneme", "pone",
              "reproduci", "reproducir", "escuchar"},
}
EXPLICIT = {"quiero", "quiere", "necesito", "busca", "buscame", "buscar", "dame", "decime",
            "dime", "consulta", "consultame", "cuanta", "cuanto", "cuantas",
            "abri", "abre", "abrir", "poneme", "pone", "reproduci", "escuchar",
            "reproducir", "mostrame", "cotizacion"}


def domain(text):
    words = set(normalize(text).split())
    found = {name for name, terms in DOMAIN_TERMS.items() if words & terms}
    if found & {"hardware", "exchange"} and not words & {"youtube", "musica", "cancion", "canciones"}:
        found.discard("media")
    return next(iter(found)) if len(found) == 1 else None


def explicit_domain(text):
    return domain(text) if set(normalize(text).split()) & EXPLICIT else None


def generic_music(text):
    """Only a bounded, unambiguous missing-query request, not arbitrary media."""
    words = normalize(text).split()
    if not words or not set(words) & {"musica", "cancion", "canciones"}:
        return False
    return set(words) <= {"albert", "hola", "quiero", "quisiera", "escuchar",
        "musica", "cancion", "canciones", "una", "unas", "poneme", "pone",
        "reproduci", "reproducir", "por", "favor", "en", "youtube"}


DESCRIPTORS = {
    Intent.HARDWARE: DOMAIN_TERMS["hardware"] | {"y", "de", "la", "el", "capacidad",
        "disponible", "disponibles", "estado", "total", "libre"},
    Intent.EXCHANGE_RATE: DOMAIN_TERMS["exchange"] | {"y", "de", "del", "el", "la",
        "oficial", "precio", "valor", "compra", "venta"},
}


def redundant_descriptor(intent, query, evidence):
    """Accept only literal, domain-specific redundant parameter descriptions."""
    if intent not in DESCRIPTORS or not safe_query(query):
        return False
    words = set(normalize(query).split())
    return (bool(words & DOMAIN_TERMS[CONTRACTS[intent].domain])
            and words <= DESCRIPTORS[intent]
            and bool(re.search(r"(?<!\w)" + re.escape(query) + r"(?!\w)",
                                evidence, flags=re.IGNORECASE)))
