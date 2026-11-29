"""Bounded LLM conversation with read-only, typed application tools.

No arbitrary URLs, database operators, filesystem paths or executable expressions
are accepted from the model. Financial figures are resolved from tool evidence.
"""
import datetime as dt
import json
import math
import os
import re
import time
import urllib.error
import urllib.request
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from pymongo.errors import PyMongoError

from business_analytics import INDIA
from favorita_history import HistoricalSourceUnavailable
from copilot import ROOT, Plan, ProviderUnavailable, is_business_question, local_plan, result
from llm_config import llm_config

KNOWLEDGE = ROOT / 'PROJECT_KNOWLEDGE.md'
RULEBOOK = ROOT / 'AI_RULEBOOK.md'
MAX_RESPONSE = 200_000
MAX_TOOLS = 9


def search_project(query):
    """Search one explicitly allowlisted document; never a model-supplied path."""
    sections = re.split(r'\n(?=## )', KNOWLEDGE.read_text(encoding='utf-8'))
    stop = {'what','which','when','where','would','could','should','about','project','vyaparai',
            'this','that','have','does','with','from','there','their','please','explain','work','works',
            'how','the','and','for','can','are','our','use','used','you','your','why','tell','data'}
    tokens = {t for t in re.findall(r'[a-z][a-z_]{2,}', query.casefold()) if t not in stop}
    ranked = []
    for index, section in enumerate(sections):
        title, _, text = section.partition('\n')
        words = set(re.findall(r'[a-z][a-z_]{2,}', section.casefold()))
        matches = tokens & words
        score = len(matches) + 2 * len(tokens & set(title.casefold().split()))
        if score:
            ranked.append((score, index, {'title':title.lstrip('# '), 'file':'PROJECT_KNOWLEDGE.md',
                                         'excerpt':text.strip()[:3500]}))
    ranked.sort(key=lambda r:(-r[0], r[1]))
    return {'matches':[r[2] for r in ranked[:4]],
            'note':'Architecture documentation, not a live data query. Current figures require analytics tools.'}


def request_message(messages, tools, deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise ProviderUnavailable('AI provider time limit reached. Retry a narrower question.')
    config = llm_config()
    if not config.configured:
        raise ProviderUnavailable(config.error or 'No AI API key is configured. Set '+config.key_variable+' on the backend.')
    body = {'model':config.model,'messages':messages,'tools':tools,'tool_choice':'required','parallel_tool_calls':False}
    if config.provider == 'openrouter':
        # Nemotron supports function calling, not enforced structured output.
        # Validation remains mandatory in our tool dispatcher and final renderer.
        body['tools'] = json.loads(json.dumps(tools))
        for tool in body['tools']:tool['function'].pop('strict',None)
        body.update(max_tokens=2500,provider={'allow_fallbacks':False})
        if config.model.startswith('nvidia/nemotron'):body['reasoning']={'enabled':False}
    else:
        body.update(store=False,max_completion_tokens=2500)
    request = urllib.request.Request(config.endpoint, data=json.dumps(body,allow_nan=False).encode(),
                                    headers={'Authorization':'Bearer '+config.key,'Content-Type':'application/json'})
    try:
        # Do not forward keys to an HTTP redirect destination.
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                return None
        opener = urllib.request.build_opener(NoRedirect)
        with opener.open(request, timeout=min(22, remaining)) as response:
            raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            raise ValueError('Oversized provider response')
        payload = json.loads(raw)
        message = payload['choices'][0]['message']
        calls = message.get('tool_calls')
        # Some OpenAI-compatible endpoints batch tool calls even when parallel
        # calls are disabled. Validate every bounded call before dispatching it.
        if not isinstance(calls,list) or not 1 <= len(calls) <= 4:
            raise ValueError('Expected one to four tool calls')
        ids=set()
        for index, call in enumerate(calls,1):
            if not isinstance(call,dict):
                raise ValueError('Invalid tool call')
            function = call.get('function')
            if not isinstance(function,dict) or not isinstance(function.get('name'),str):
                raise ValueError('Invalid function call')
            # A few OpenAI-compatible gateways return already-decoded arguments
            # or omit the redundant type/id fields. Normalize those safe forms
            # before passing the call through the same strict schema checks.
            call_id = call.get('id') or 'call_normalized_'+str(index)
            if not isinstance(call_id,str) or len(call_id)>150 or call_id in ids:
                raise ValueError('Invalid tool call ID')
            call_type = call.get('type','function')
            if call_type != 'function':
                raise ValueError('Invalid tool call type')
            arguments = function.get('arguments')
            if isinstance(arguments,dict):
                function['arguments'] = json.dumps(arguments,ensure_ascii=False,allow_nan=False)
            elif not isinstance(arguments,str):
                raise ValueError('Invalid arguments')
            call['id'] = call_id
            call['type'] = 'function'
            ids.add(call_id)
        output = {'role':'assistant','content':None,'tool_calls':calls}
        if config.provider=='openrouter' and isinstance(message.get('reasoning_details'),list):
            output['reasoning_details']=message['reasoning_details']
        return output
    except urllib.error.HTTPError as exc:
        hints = {400:'AI provider rejected the request. Check that the selected model supports the requested tool calls.',
                 401:'AI provider authentication failed. Check '+config.key_variable+' on the backend.',
                 402:'AI provider credits or account access are insufficient. Check the selected model and account limits.',
                 403:'AI provider access denied. Check project permissions and model access.',
                 404:'AI model or endpoint is unavailable. Check the exact model ID and function-calling support.',
                 429:'AI quota or rate limit reached. Check API billing or retry later.'}
        raise ProviderUnavailable(hints.get(exc.code,'AI provider request failed. Check provider status and model compatibility.')) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ProviderUnavailable('AI provider is unreachable or timed out. Check the backend network connection.') from None
    except (ValueError, TypeError, KeyError, IndexError):
        raise ProviderUnavailable('AI provider returned an invalid tool response. Check model function-calling support.') from None


class Arguments(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Search(Arguments):
    query: str = Field(min_length=1,max_length=500)


class Catalogue(Arguments):
    source: Literal['favorita','forecast']


class DataQuery(Plan):
    question: str = Field(default='',max_length=700,description='Narrow sub-question for this one tool call, preserving the user\'s intent and literal entities. Helps isolate multi-part questions, including units versus revenue rankings.')


class Forecast(Arguments):
    source: Literal['favorita_csv','favorita_mongo','pos']
    granularity: Literal['day','week','month'] = 'day'
    horizon: int = Field(default=14,ge=1,le=90)
    start_date: str = Field(default='',max_length=10)
    end_date: str = Field(default='',max_length=10)
    store_nbr: int | None = Field(default=None,ge=1,le=10000)
    family: str = Field(default='',max_length=100)
    product: str = Field(default='',max_length=150)
    category: str = Field(default='',max_length=150)


class Calculate(Arguments):
    operation: Literal['sum','difference','product','ratio','mean','minimum','maximum']
    references: list[str] = Field(min_length=1,max_length=50)
    label: str = Field(min_length=1,max_length=100)
    unit: str = Field(default='',max_length=40)


class Finish(Arguments):
    answer: str = Field(min_length=1,max_length=6000)
    evidence_ids: list[str] = Field(default_factory=list,max_length=10)


MODELS = {'query_data':DataQuery, 'source_catalogue':Catalogue,
          'fit_forecast':Forecast, 'calculate':Calculate, 'present_answer':Finish}
DESCRIPTIONS = {
    'query_data':'Query verified inventory, POS or Favorita analytics. Call multiple times for combined questions. Source selection is enforced. Top rows are truncated: do not sum them as catalogue totals. Forecast daily shortcuts also available; prefer fit_forecast for real fitting.',
    'source_catalogue':'Inspect business data availability, historical families/stores/date ranges or forecast coverage. Do not request internal application or provider status.',
    'fit_forecast':'Fit genuine daily/weekly/monthly time-series models, compare on validation and final chronological test, return demand and errors. Never saves a run or changes stock. Favorita storage is enforced from the UI. Operational POS needs actual history. Unknown periods remain unknown; no zero-fill or restocking assumptions are invented.',
    'calculate':'Calculate ONLY from numeric evidence references such as E2.metrics.0.value. Operations use all listed values in order. Ratio/difference require exactly two. No Python, expressions, model constants or raw database queries.',
    'present_answer':'Finish with a short, natural retail business answer or brief scope redirection. Keep evidence IDs out of the answer text; pass them only in evidence_ids. Every live number must use a scalar evidence placeholder, e.g. {{E2.metrics.0.value}}. Do not invent facts. Evidence IDs must exist in this turn.'}


def tool_schema(name):
    schema = MODELS[name].model_json_schema()
    schema['required'] = list(schema['properties'])
    for prop in schema['properties'].values():
        prop.pop('default',None)
    return {'type':'function','function':{'name':name,'description':DESCRIPTIONS[name],
                                        'strict':True,'parameters':schema}}


def check_connection():
    config=llm_config()
    if not config.configured:
        return {'ok':False,'configured':False,'provider':config.provider,'message':config.error or 'LLM is not connected. Set '+config.key_variable+' in backend/.env, then restart the backend.'}
    try:
        message = request_message([{'role':'system','content':'Test function calling only. Call present_answer with answer Connected and an empty evidence_ids list.'}],
                                  [tool_schema('present_answer')],time.monotonic()+25)
        if len(message['tool_calls'])!=1:raise ValueError()
        call = message['tool_calls'][0]['function']
        if call['name'] != 'present_answer':
            raise ValueError()
        Finish.model_validate_json(call['arguments'])
        return {'ok':True,'configured':True,'provider':config.provider,'model':config.model,
                'message':config.label+' connection and function calling verified. Database availability is checked separately.'}
    except (ProviderUnavailable, ValueError) as exc:
        # Reuse sanitized provider message; never expose provider response bodies.
        return {'ok':False,'configured':True,'message':str(exc) if isinstance(exc,ProviderUnavailable) else 'Provider function-call validation failed.'}


def scalar(evidence, reference):
    if not re.fullmatch(r'E\d+(?:\.[A-Za-z_][A-Za-z_0-9]*|\.\d+)+', reference):
        raise ValueError('Use an existing scalar evidence path, such as E1.metrics.0.value.')
    parts = reference.split('.')
    if parts[0] not in evidence:
        raise ValueError('Unknown evidence reference.')
    value = evidence[parts[0]]['data']
    try:
        for part in parts[1:]:
            value = value[int(part)] if isinstance(value,list) else value[part]
    except (KeyError, IndexError, TypeError, ValueError):
        raise ValueError('Evidence path does not exist.') from None
    if not isinstance(value,(str,int,float,bool,type(None))):
        raise ValueError('Evidence path must point to a scalar, not a whole object.')
    return value


def render_answer(finish, evidence):
    ids = set(finish.evidence_ids)
    if not ids.issubset(evidence):
        raise ValueError('Only cite evidence IDs returned in this turn.')
    text = finish.answer
    citations = set(re.findall(r'\[(E\d+)\]',text))
    if not citations.issubset(ids):
        raise ValueError('Every citation must be included in evidence_ids.')
    paths = re.findall(r'\{\{([^{}]+)\}\}',text)
    for path in paths:
        if path.split('.')[0] not in ids:
            raise ValueError('Every value placeholder needs its evidence ID in evidence_ids.')
    remaining = re.sub(r'\{\{[^{}]+\}\}|\[E\d+\]','',text)
    if re.search(r'\d',remaining) or '{{' in remaining or '}}' in remaining:
        raise ValueError('Do not invent numeric literals. Use evidence placeholders for dates, numbers and model names; spell conceptual constants in words.')
    def replace(match):
        value = scalar(evidence,match[1])
        if value is None:return 'unavailable'
        if isinstance(value,float):return format(value,',.4f').rstrip('0').rstrip('.')
        if isinstance(value,int):return format(value,',')
        return str(value)
    rendered = re.sub(r'\{\{([^{}]+)\}\}',replace,text)
    # Tool-capable open models sometimes supply valid evidence_ids and values
    # without duplicating IDs in prose. Add those verified citations ourselves;
    # do not spend another model round just to repair presentation formatting.
    missing = [ref for ref in dict.fromkeys(finish.evidence_ids) if ref not in citations]
    return rendered+(' '+' '.join('['+ref+']' for ref in missing) if missing else '')


# The prompt has two distinct instruction layers above Nemotron. Server checks
# below the model enforce the same boundary even if it ignores either layer.
GUARDRAIL_LAYER = RULEBOOK.read_text(encoding='utf-8')
NEMOTRON_LAYER = '''

## Layer 2 — Nemotron business assistant
You interpret the shop question and use only the verified business tools listed here.
Use query_data, source_catalogue, fit_forecast and calculate for current business
facts. Respect the selected source; sample records, operational data and
external history are separate. Never infer sales from stock or treat missing
data as zero. Do not search project documentation or describe how the software
is built. Never change products, stock, prices or sales. Purchase-order drafts
and approvals are handled by a separate server-side flow; never claim an order
was sent or approved based on a model response.

Answer in everyday language and vary the response to fit the question. Give a
count for a count question, a short explanation for a business-term question,
the requested grouping for a grouping question, and a ranked list for a ranking
question. Do not return the same catalogue summary for every request. Keep the
answer brief; avoid technical terms, tool names, evidence IDs, and unnecessary
notes. For live facts, use current-turn tool results only. Finish business-data
answers with present_answer; use only verified value placeholders for numbers.
You may answer a simple business definition without looking up data, but do not
invent current shop facts.'''
SYSTEM = '## Layer 1 — Business rules and guardrails\n' + GUARDRAIL_LAYER + NEMOTRON_LAYER


class ConversationAgent:
    def __init__(self, service, transport=None):
        self.service = service
        self.transport = transport or request_message
        self.evidence = {}
        self.trace = []
        self.last_plan = Plan()
        self.expected_plan = Plan()
        self.enforce_expected_intent = False
        self.last_query_data = None
        self.last_query_evidence_id = None

    def record(self, kind, title, data):
        # All tools return explicit JSON-safe projections, not database objects.
        data = json.loads(json.dumps(data,default=str,allow_nan=False))
        if len(json.dumps(data)) > 60000:
            raise ValueError('Query evidence is too large. Use narrower filters.')
        ref = 'E'+str(len(self.evidence)+1)
        item = {'id':ref,'kind':kind,'title':title,'data':data}
        self.evidence[ref] = item
        return item

    def dispatch(self, name, args, question):
        s = self.service
        if name == 'source_catalogue':
            if args.source == 'favorita':return s.history[question.historical_source].metadata()
            source = 'favorita_'+question.historical_source if question.source in ['favorita','forecast'] or 'favorita' in question.query.casefold() else 'pos'
            return s.demand.sources.metadata(source)
        if name == 'query_data':
            p = Plan.model_validate(args.model_dump(exclude={'question'}))
            text = getattr(args,'question','') or question.query
            # The model may phrase the answer, but a clear user request decides
            # which business lookup is allowed to run.
            if self.enforce_expected_intent and self.expected_plan.intent in {'count','low_stock','out_of_stock','potential_profit',
                                             'restock','supplier_summary','product','unit_profit','margin',
                                             'price','value','categories','top_products','gross_profit',
                                             'transactions','aov','payments'}:
                p=self.expected_plan.model_copy(deep=True)
                text=question.query
            if question.source != 'auto' and p.source != question.source:
                raise ValueError('The UI data source is '+question.source+'. Ask the user to change it before querying another source.')
            self.last_plan = p
            if p.source == 'inventory':return s.inventory(p,text)
            if p.source == 'pos':return s.pos(p,text)
            if p.source == 'favorita':return s.favorita(p,question.model_copy(update={'query':text}))
            if p.source == 'forecast':
                if (p.forecast_data == 'practice' or re.search(r'\b(sample|synthetic|practice|demo)\b',text,re.I)) and not self.explicit_practice(question):
                    raise ValueError('Synthetic practice must be explicitly requested by the user.')
                if p.forecast_data.startswith('favorita_') and p.forecast_data != 'favorita_'+question.historical_source:
                    raise ValueError('Use the Favorita storage selected in the UI.')
                return s.forecast(p,text)
            raise ValueError('I can only help with supported retail business questions.')
        if name == 'fit_forecast':
            from demand_forecasting import ForecastRequest
            if question.source not in ['auto','forecast']:
                raise ValueError('Choose auto or demand forecasts in the UI to fit a forecast.')
            if args.source.startswith('favorita_') and args.source != 'favorita_'+question.historical_source:
                raise ValueError('Use the Favorita storage selected in the UI.')
            params = args.model_dump(exclude={'product'})
            if args.source == 'pos':
                if s.db is None:raise ValueError('Operational POS forecasting is unavailable on the presentation server. Sample receipts cannot be substituted.')
                if args.product:
                    matches = [p for p in s.products() if args.product.casefold() in (str(p.get('sku',''))+' '+str(p.get('name',''))).casefold()]
                    if len(matches) != 1:raise ValueError('The product is missing or ambiguous. Ask for one exact operational SKU.')
                    params['product_id'] = str(matches[0]['_id'])
            elif args.product:
                raise ValueError('Favorita is store-family data, not operational SKU data. Use family instead of product.')
            report = s.demand.run(ForecastRequest(**params,save_run=False))
            self.last_plan = Plan(source='forecast',intent='demand',forecast_data=args.source,store=args.store_nbr,family=args.family)
            keys = ['source','entity','granularity','horizon','selected_model','selected_label','selection_rule',
                    'selected_test','forecast_total','unit','uncertainty','notes','quality','split','refit_through','restocking']
            out = {k:report[k] for k in keys if k in report}
            out['future'] = report['future']
            out['models'] = report['models']
            return out
        if name == 'calculate':
            values = [scalar(self.evidence,path) for path in args.references]
            if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) for x in values):
                raise ValueError('Calculator inputs must be finite numeric evidence, not missing data or strings.')
            if args.operation in ['difference','ratio'] and len(values) != 2:
                raise ValueError('Difference/ratio require exactly two evidence values.')
            if args.operation == 'ratio' and values[1] == 0:raise ValueError('Cannot divide by zero.')
            # Decimal avoids avoidable currency arithmetic errors; no eval or expressions.
            v = [Decimal(str(x)) for x in values]
            operations = {'sum':lambda:sum(v),'difference':lambda:v[0]-v[1],
                          'product':lambda:math.prod(v),'ratio':lambda:v[0]/v[1],
                          'mean':lambda:sum(v)/len(v),'minimum':lambda:min(v),'maximum':lambda:max(v)}
            value = float(operations[args.operation]())
            if not math.isfinite(value):raise ValueError('Calculation is outside the supported numeric range.')
            return {'value':value,'label':args.label,'unit':args.unit,'operation':args.operation,'references':args.references,
                    'note':'Computed from the cited values only. Units and interpretation must match the operands. Displayed table subsets are not full-dataset totals.'}
        raise ValueError('Unsupported tool.')

    @staticmethod
    def explicit_practice(question):
        texts=[question.query]+[m.content for m in question.messages if m.role=='user']
        return any(re.search(r'\b(sample|synthetic|practice|demo)\b',text,re.I) for text in texts)

    def ask(self, question):
        if not is_business_question(question):
            data = result("I can help with your shop's products, stock, suppliers, sales, profit, and forecasts.")
            return {**data,'engine':'business_scope_guard','answer_mode':'scope_redirect',
                    'plan':Plan().model_dump(),'is_demo':False,
                    'queried_at':dt.datetime.now(dt.timezone.utc).isoformat()}
        self.expected_plan=local_plan(question)
        self.enforce_expected_intent=not bool(re.search(r'\b(?:and|also|compare|versus|vs)\b',question.query,re.I))
        # Bound the whole chat turn, not just each individual network call.
        # A free hosted model can stall for multiple tool turns; fail over to
        # the local business parser before the browser's request expires.
        deadline = time.monotonic()+30
        context = {'india_date':dt.datetime.now(INDIA).date().isoformat(),
                   'selected_source':question.source,'favorita_storage':question.historical_source,
                   'mode':'presentation' if self.service.store is not None else 'operational',
                   'previous_plan':question.previous.model_dump() if question.previous else None}
        # Layer 3 — the UI's prior chat stays as conversation context, and the
        # current question remains a separate user message after both rule layers.
        messages = [{'role':'system','content':SYSTEM+'\nCurrent request context: '+json.dumps(context)}]
        messages.extend(m.model_dump() for m in question.messages)
        messages.append({'role':'user','content':question.query})
        tools = [tool_schema(name) for name in MODELS]
        for turn in range(MAX_TOOLS):
            finish_only = turn == MAX_TOOLS-1 or len(self.trace)>=12
            available = [tool_schema('present_answer')] if finish_only else tools
            message = self.transport(messages,available,deadline)
            messages.append(message)
            # Calculations in a provider batch may depend on evidence produced
            # by another call in that same batch. Execute data-producing calls
            # first, keeping their relative order, then calculate. Tool replies
            # are sent back in the original order required by the provider API.
            calls = message['tool_calls']
            execution_calls = sorted(
                calls,
                key=lambda c: 1 if c.get('function',{}).get('name') == 'calculate' else 0,
            )
            tool_outputs = {}
            for call in execution_calls:
                name = call['function']['name']
                try:
                    if name not in MODELS or (finish_only and name != 'present_answer'):
                        raise ValueError('Unsupported tool. Finish the answer now.')
                    args = MODELS[name].model_validate_json(call['function']['arguments'])
                    if name == 'present_answer':
                        if len(message['tool_calls'])!=1:
                            raise ValueError('present_answer must be the only tool call in its message. Read the other tool results, then finish.')
                        if not args.evidence_ids:
                            raise ValueError('Look up the requested business data and attach its current-turn evidence before answering.')
                        if (self.enforce_expected_intent and self.expected_plan.intent in {
                                'count','low_stock','out_of_stock','potential_profit','restock',
                                'supplier_summary','product','unit_profit','margin','price','value',
                                'categories','top_products','gross_profit','transactions','aov','payments'}
                                and self.last_query_data is None):
                            raise ValueError('Run the matching business-data lookup before answering this question.')
                        if (self.enforce_expected_intent and self.last_query_data and self.last_query_evidence_id
                                and not self.answer_matches_request(args.answer,question,self.expected_plan)):
                            return self.response(self.last_query_data['answer'],
                                                 Finish(answer=self.last_query_data['answer'],
                                                        evidence_ids=[self.last_query_evidence_id]))
                        cited = [self.evidence.get(ref) for ref in args.evidence_ids]
                        failures_only = bool(cited) and all(
                            item is not None and (
                                item['kind'] == 'tool_error' or
                                (isinstance(item.get('data'),dict) and 'error' in item['data'])
                            )
                            for item in cited
                        )
                        if failures_only:
                            order_request = re.search(r'\b(purchase\s+order|place\s+(?:an?\s+)?order|submit\s+(?:an?\s+)?order)\b',question.query,re.I)
                            safe_answer = ('I could not check the inventory just now. I cannot place orders, but I can show you which items need restocking.'
                                           if order_request else 'I could not check that just now. Please try again in a moment.')
                            args = args.model_copy(update={'answer':safe_answer})
                        return self.response(render_answer(args,self.evidence),args)
                    if len(self.trace)>=12:
                        raise ValueError('Data tool limit reached. Finish using the available evidence.')
                    try:
                        data = self.dispatch(name,args,question)
                    except (PyMongoError,HistoricalSourceUnavailable):
                        data = {'error':'The selected database is unavailable. Check MongoDB connection, DNS/network and Atlas access. No sample data was substituted.'}
                    except (FileNotFoundError,OSError):
                        data = {'error':'The selected business dataset is unavailable.'}
                    except ValueError:
                        raise
                    output = self.record(name,DESCRIPTIONS[name].split('.')[0],data)
                    if name=='query_data' and isinstance(data,dict) and data.get('answer'):
                        self.last_query_data=data;self.last_query_evidence_id=output['id']
                    self.trace.append({'tool':name,'evidence_id':output['id'],'arguments':args.model_dump()})
                except (ValidationError,ValueError,ArithmeticError) as exc:
                    error = 'Tool arguments are invalid; follow the declared schema.' if isinstance(exc,ValidationError) else str(exc)
                    output = self.record('tool_error',name if name in MODELS else 'Unsupported tool',{'error':error[:350]})
                tool_outputs[call['id']] = output
            for call in calls:
                output = tool_outputs[call['id']]
                messages.append({'role':'tool','tool_call_id':call['id'],'content':json.dumps(output,ensure_ascii=False,allow_nan=False)})
        raise ProviderUnavailable('The LLM could not produce a grounded answer within the tool limit. Try a narrower question.')

    @staticmethod
    def answer_matches_request(answer,question,plan):
        text=answer.casefold()
        checks={
            'count':r'\b(?:\d[\d,]*|no|one|two|three|four|five)\s+(?:products?|items?)\b',
            'low_stock':r'low.stock|reorder level|below (?:the )?reorder|restock|no products',
            'out_of_stock':r'out of stock|zero stock|sold out|no products',
            'potential_profit':r'\btop\b|\branked\b|most profitable|highest (?:potential )?profit|profit per|products? ranked',
            'restock':r'restock|purchase|reorder|low.stock|no products',
            'supplier_summary':r'supplier|grouped|breakdown',
            'product':r'product code|sku|product numbers?',
            'unit_profit':r'profit per|per unit|per item',
            'margin':r'margin|markup',
            'price':r'price|cost',
            'value':r'value|worth|valuation',
            'categories':r'categor',
            'top_products':r'\b(?:top|best|highest|most|sold|selling|units sold|sales)\b',
            'gross_profit':r'profit|margin',
            'transactions':r'transaction|receipt|bill|order',
            'aov':r'average|order value',
            'payments':r'payment|cash|card|upi',
        }
        if plan.intent=='product' and re.search(r'product numbers?|product codes?|sku numbers?',question.query,re.I):
            return bool(re.search(checks['product'],text))
        pattern=checks.get(plan.intent)
        return True if not pattern else bool(re.search(pattern,text))

    def response(self, answer, finish):
        cited = [self.evidence[k] for k in finish.evidence_ids]
        data = result(answer)
        for item in cited:
            d = item['data']
            sources = d.get('sources',[])
            # Catalogue metadata has a mapping of source availability, whereas
            # analytics results have a list of provenance objects.
            if isinstance(sources,list):
                for source in sources:
                    if isinstance(source,dict):data['sources'].append({**source,'evidence_id':item['id']})
            elif item['kind']=='source_catalogue':
                data['sources'].append({'name':'Business data availability','kind':'source_metadata','is_demo':False,'evidence_id':item['id']})
            if isinstance(d.get('source'),dict):data['sources'].append({**d['source'],'evidence_id':item['id']})
            for m in d.get('metrics',[]):data['metrics'].append({**m,'label':item['id']+' · '+m['label']})
            if not data['table']['rows'] and d.get('table',{}).get('rows'):data['table']=d['table']
            data['notes'].extend(d.get('notes',[]))
        data['notes'] = list(dict.fromkeys(n for n in data['notes'] if isinstance(n,str) and n))
        config=llm_config()
        return {**data,'engine':config.provider,'answer_mode':'llm_conversation','plan':self.last_plan.model_dump(),
                'is_demo':any(s.get('is_demo') for s in data['sources']),
                'queried_at':dt.datetime.now(dt.timezone.utc).isoformat(),'evidence':cited,'tool_trace':self.trace,
                'model':config.model,'provider':config.provider}
