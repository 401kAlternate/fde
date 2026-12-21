import os, sqlite3, uuid
from contextlib import closing
import streamlit as st
import lifecycle as lc
import public_demo
from triage import CATEGORIES

def main():
    st.set_page_config(page_title="Relay | Forward Deployed Engineering",layout="wide")
    hosted=public_demo.enabled()
    # The hosted browser never opens the shared database or uses service credentials.
    db=public_demo.workspace(st.session_state).path if hosted else os.environ.get("FDE_DB","tickets.sqlite")
    import secrets
    password=None if hosted else os.environ.get("RELAY_OPERATOR_PASSWORD")
    if password and not st.session_state.get("operator_authenticated"):
        st.title("Relay — Operator sign in")
        with st.form("signin"):
            entered=st.text_input("Operator password",type="password")
            if st.form_submit_button("Sign in"):
                if secrets.compare_digest(entered.encode(),password.encode()):
                    st.session_state["operator_authenticated"]=True
                    st.rerun()
                else: st.error("Invalid credentials")
        return
    if password and st.sidebar.button("Sign out"):
        st.session_state.pop("operator_authenticated",None)
        st.rerun()
    if hosted:
        st.sidebar.success("Public sandbox · session-local synthetic data")
        if st.sidebar.button("Reset my demo",key="public_reset"):
            public_demo.reset(st.session_state)
            st.rerun()
    elif not password:
        st.sidebar.warning("Unauthenticated demo: synthetic data only")
    st.sidebar.title("Relay")
    st.sidebar.caption("Forward Deployed Engineering · customer delivery lab")
    page=st.sidebar.radio("Workspace",["Overview","Customer configuration","Customer intake","Review queue","Resolution desk","Escalations","Notifications","CRM integration","Audit trail","AI quality","Impact lab","Deployment & demo"])
    st.sidebar.caption("No external sends · disposable session" if hosted else "Local trusted operator • synthetic demo")
    if hosted:
        import re
        deployed=os.environ.get("RENDER_GIT_COMMIT","")
        if re.fullmatch(r"[0-9a-f]{40}",deployed):
            st.sidebar.caption("Deployed commit: "+deployed[:12])
    def rows(sql):
        with closing(lc.connect(db)) as c: return [dict(r) for r in c.execute(sql)]
    def refresh(): st.rerun()
    def act(fn,*args,**kwargs):
        try: fn(*args,**kwargs); refresh()
        except (ValueError,sqlite3.Error) as e: st.error(str(e))
    s=lc.summary(db)
    with closing(lc.connect(db)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS pilot_config (id INTEGER PRIMARY KEY CHECK(id=1), organization TEXT NOT NULL, owner TEXT NOT NULL, sla_hours INTEGER NOT NULL, monthly_volume INTEGER NOT NULL)")
        config=conn.execute("SELECT * FROM pilot_config WHERE id=1").fetchone()
        conn.commit()
    if config:
        st.sidebar.caption("Pilot: "+config["organization"])
    st.title(page)
    if page=="Overview":
        st.header("Relay — Forward Deployed Engineering")
        st.write("A support operations pilot: turn customer requests into reviewed, assigned and resolved cases, with an audit trail and measurable acceptance criteria.")
        st.info("Synthetic demo only. No real customer data, live provider credentials or paid services are needed.")
        if hosted:
            st.caption("This browser has its own temporary workspace. Choose preset examples, approve and resolve cases, send mock notifications, and sync to a mock CRM. Reset affects only this session; data may disappear on reconnect or restart.")
        st.subheader("Start here")
        st.markdown("**1. Configure** a customer pilot. **2. Load** three sample tickets. **3. Review** and assign. **4. Resolve** cases. **5. Inspect** notification, CRM, audit and impact workspaces.")
        import demo_scenario
        left,right=st.columns(2)
        with left:
            if st.button("Load three sample tickets",key="overview_load_samples"):
                act(public_demo.load_samples if hosted else demo_scenario.load_samples,db)
            st.caption("Safe to repeat; existing cases and their decisions are preserved.")
        with right:
            if st.button("Run isolated acceptance demo",key="overview_run_demo"):
                st.session_state["isolated_demo_report"]=demo_scenario.run_demo()
            st.caption("Runs the complete synthetic workflow in a temporary database with mock receivers. Does not touch your cases.")
        report=st.session_state.get("isolated_demo_report")
        if report:
            if report["passed"]:
                st.success("Isolated acceptance demo: all checks passed")
            else:
                st.error("Isolated acceptance demo: one or more checks failed")
            st.dataframe(report["checks"],use_container_width=True)
            st.caption(report["scope"])
        st.link_button("Read the FDE case study","https://github.com/401kAlternate/fde/blob/main/docs/case-001-customer-deployment.md")
        st.divider()
        st.subheader("Current workspace")
        for col,(k,v) in zip(st.columns(4),s.items()): col.metric(k.replace("_"," ").title(),v)
        st.subheader("Customer journey")
        st.write("Intake → Review → Resolution → Notification outbox → Impact")
        st.dataframe(rows("SELECT id,category,status,created,resolved FROM cases ORDER BY created DESC"),use_container_width=True)
    elif page=="Customer configuration":
        st.caption("Configure a single-organization pilot. Use synthetic details in public demo mode.")
        with st.form("pilot_config"):
            if hosted:
                organization=st.selectbox("Fictional organization",public_demo.ORGANIZATIONS,
                    index=public_demo.ORGANIZATIONS.index(config["organization"]) if config else 0)
                owner=st.selectbox("Pilot owner",public_demo.OWNERS,
                    index=public_demo.OWNERS.index(config["owner"]) if config else 0)
            else:
                organization=st.text_input("Organization",value=config["organization"] if config else "")
                owner=st.text_input("Pilot owner",value=config["owner"] if config else "")
            sla=st.number_input("Resolution target (hours)",1,720,config["sla_hours"] if config else 24)
            volume=st.number_input("Expected monthly tickets",0,1000000,config["monthly_volume"] if config else 1000)
            if st.form_submit_button("Save configuration"):
                if not organization.strip() or not owner.strip():
                    st.error("Organization and pilot owner are required.")
                else:
                    with closing(lc.connect(db)) as conn:
                        conn.execute("INSERT INTO pilot_config VALUES(1,?,?,?,?) ON CONFLICT(id) DO UPDATE SET organization=excluded.organization,owner=excluded.owner,sla_hours=excluded.sla_hours,monthly_volume=excluded.monthly_volume",(organization.strip(),owner.strip(),sla,volume))
                        conn.commit()
                    st.rerun()
        if config: st.success("Pilot configuration saved.")
    elif page=="Customer intake":
        st.caption("Submit a fixed synthetic request as a customer." if hosted else "Submit a request as a customer in this local demo.")
        with st.form("intake",clear_on_submit=True):
            if hosted:
                sample=st.selectbox("Synthetic customer issue",list(public_demo.SAMPLE_MESSAGES),
                                    format_func=lambda k: public_demo.SAMPLE_MESSAGES[k])
                if st.form_submit_button("Submit request"): act(public_demo.submit_sample,db,sample)
                st.caption("Each sample represents one stable integration event; repeating it does not create another ticket.")
            else:
                message=st.text_area("Describe your issue")
                if st.form_submit_button("Submit request"): act(lc.intake,db,uuid.uuid4().hex[:12],message)
        if not hosted:
            import batch_intake as batch
            with st.expander("Service-desk backlog import (synthetic CSV)"):
                st.caption("Use opaque ticket IDs and synthetic messages. Preview validates the whole file; import only after confirmation. Reuse the source namespace for safe retries.")
                source=st.text_input("Source namespace", value="demo-service-desk",max_chars=32)
                uploaded=st.file_uploader("CSV export with ticket_id,message",type=["csv"])
                if uploaded is not None:
                    plan=batch.preflight(uploaded.getvalue(),source)
                    preview=plan.preview()
                    st.json(preview)
                    if plan.errors:
                        st.error("Preflight failed: no records will be imported.")
                    else:
                        confirmed=st.checkbox("I confirm this CSV contains only synthetic records")
                        if st.button("Import validated backlog",disabled=not confirmed):
                            report=batch.execute(plan,batch.local_submit(db))
                            if report["complete"]:
                                st.success("All unique records acknowledged. Replays do not create new tickets.")
                            else:
                                st.warning("Import incomplete. Inspect row outcomes and retry the unchanged export with the same namespace.")
                            st.json(report)
        st.dataframe(rows("SELECT id,message,status FROM cases ORDER BY created DESC"))
    elif page=="Review queue":
        for r in rows("SELECT * FROM cases WHERE status='pending'"):
            with st.container(border=True):
                st.write(r["id"],r["message"])
                st.caption("Rule suggestion: "+r["prediction"])
                shadow=lc.shadow_predictions(db,r["id"])
                if lc.shadow_paused():
                    st.caption("Shadow candidate paused; incumbent/manual review only.")
                elif not shadow:
                    import job_queue
                    jobs=job_queue.records(db,r["id"])
                    if jobs:
                        st.caption(f"Background shadow job: {jobs[0]['status']} ({jobs[0]['attempts']}/3 attempts); rule/manual review is still available.")
                if shadow and not lc.shadow_paused():
                    v=shadow[0]
                    if v["category"] is None:
                        st.caption("Shadow candidate unavailable; incumbent unchanged.")
                    else:
                        st.caption(f"Shadow candidate: {v['category']} | {v['attention'].replace('_',' ')} | {v['model_version']} — advisory only")
                import decision_provenance as provenance
                if password and os.environ.get("OPENAI_API_KEY") and os.environ.get("OPENAI_MODEL"):
                    consent=st.checkbox("Allow this ticket text to be sent to the configured AI provider",key="consent"+r["id"])
                    if st.button("Generate AI suggestion",key="ai"+r["id"],disabled=not consent):
                        try:
                            result=provenance.generate(db,r["id"],consent=consent)
                            st.session_state["review_suggestion"+r["id"]]=result["suggestion_id"]
                            st.session_state["cat"+r["id"]]=result["category"]
                        except (ValueError,sqlite3.Error):
                            st.error("Suggestion unavailable; use the rule and manual review.")
                stored=provenance.suggestions(db,r["id"])
                chosen=None
                if stored:
                    by_id={x["suggestion_id"]:x for x in stored}
                    chosen=st.selectbox("Suggestion considered during review",[None]+list(by_id),
                        key="review_suggestion"+r["id"],
                        format_func=lambda v: "Rule/manual only" if v is None else
                            f"#{v}: {by_id[v]['category']} ({by_id[v]['source']})")
                    st.caption("Selection links the evidence to your decision; category still requires human approval.")
                cat=st.selectbox("Assign category",CATEGORIES,index=CATEGORIES.index(r["prediction"]),key="cat"+r["id"])
                if hosted:
                    owner=st.selectbox("Assigned operator",public_demo.OWNERS,
                        index=public_demo.OWNERS.index(config["owner"]) if config else 0,key="owner"+r["id"])
                else:
                    owner=st.text_input("Assigned operator",value=config["owner"] if config else "Demo operator",key="owner"+r["id"])
                if st.button("Approve and route",key="a"+r["id"]):
                    act(lc.approve,db,r["id"],cat,owner,suggestion_id=chosen)
        if not s["pending"]: st.info("No pending requests.")
    elif page=="Resolution desk":
        for r in rows("SELECT cases.*,assignments.owner FROM cases LEFT JOIN assignments ON cases.id=assignments.case_id WHERE status='routed'"):
            with st.container(border=True):
                st.write(r["category"],r["message"])
                st.caption("Assigned operator: "+(r["owner"] or "Unassigned legacy case"))
                answer=(st.selectbox("Synthetic resolution",public_demo.RESOLUTIONS,key="r"+r["id"],
                                     index=CATEGORIES.index(r["category"])) if hosted else
                        st.text_area("Resolution",key="r"+r["id"]))
                if st.button("Resolve request",key="b"+r["id"]): act(lc.resolve,db,r["id"],answer)
        if not s["routed"]: st.info("No routed requests.")
        st.dataframe(rows("SELECT id,category,resolution,resolved FROM cases WHERE status='resolved'"))
    elif page=="Escalations":
        import escalation
        target=config["sla_hours"] if config else 24
        st.caption(f"Scan open cases against the current {target}-hour target.")
        if st.button("Scan overdue cases"):
            count=escalation.scan(db,target)
            st.success(f"{count} new escalations recorded.")
        data=escalation.queue(db)
        st.metric("Open escalations",sum(r["status"]!="resolved" for r in data))
        st.dataframe(data)
        st.caption("Manual scan; resolved cases remain visible as historical records.")
    elif page=="Notifications":
        st.caption("Local mock notification receipts." if hosted else "Operator-triggered webhook delivery; use synthetic data only.")
        data=rows("SELECT * FROM notification_outbox")
        st.dataframe(data)
        import delivery
        st.dataframe(delivery.receipts(db))
        if "delivery_result" in st.session_state:
            st.write("Delivery result: "+st.session_state.pop("delivery_result"))
        uncertain=delivery.unresolved(db)
        if uncertain:
            st.warning("Uncertain delivery: retry is blocked until the receiver is checked.")
            st.dataframe(uncertain)
            if password:
                case_id,attempt,prior=st.selectbox("Attempt to reconcile",
                    [(r["case_id"],r["attempt"],r["status"]) for r in uncertain],
                    format_func=lambda r: f"{r[0]} / attempt {r[1]} / {r[2]}")
                with st.form(f"reconcile:{case_id}:{attempt}:{prior}"):
                    outcome=st.radio("Verified receiver outcome",["received","not_received"])
                    evidence=st.text_input("Non-sensitive receiver verification reference",max_chars=256)
                    confirmed=st.checkbox("I verified the receiver record and confirmed the previous sender is stopped")
                    if st.form_submit_button("Record verified outcome"):
                        act(delivery.reconcile,db,case_id,attempt,prior,outcome,evidence,sender_stopped=confirmed)
            else:
                st.info("Reconciliation requires the operator password.")
        history=delivery.reconciliation_history(db)
        if history:
            st.subheader("Reconciliation history")
            st.dataframe(history)
        if hosted:
            accepted={r["case_id"] for r in delivery.receipts(db) if r["status"]=="accepted"}
            unsent=[r["case_id"] for r in data if r["case_id"] not in accepted]
            st.info("Mock receiver only. No external messages will be delivered.")
            if unsent:
                key=st.selectbox("Synthetic notification",unsent)
                if st.button("Send to mock receiver"):
                    act(public_demo.mock_notification,db,key)
        elif os.environ.get("RELAY_WEBHOOK_URL") and password and data:
            key=st.selectbox("Notification", [r["case_id"] for r in data])
            consent=st.checkbox("Send this synthetic resolution to the configured webhook")
            if st.button("Deliver or retry",disabled=not consent):
                try:
                    status=delivery.deliver(db,key)
                    st.session_state["delivery_result"]=status
                    st.rerun()
                except ValueError as exc: st.error(str(exc))
        else: st.info("Delivery requires configured HTTPS webhook and operator password.")
        import json
        st.download_button("Export notification outbox",json.dumps(data,indent=2),"outbox.json","application/json")
    elif page=="CRM integration":
        import crm_sync
        data=crm_sync.records(db)
        st.caption("Resolved case metadata only; no customer message or resolution text.")
        if "crm_result" in st.session_state:
            st.warning(st.session_state.pop("crm_result"))
        st.dataframe(data)
        pending=[r["id"] for r in data if r["retry_eligible"]]
        uncertain=[r for r in data if r["state"]=="review_required"]
        counts=st.columns(3)
        counts[0].metric("Unsynchronized cases",sum(r["state"]!="synced" for r in data))
        counts[1].metric("Verification required",len(uncertain))
        counts[2].metric("Retry exhausted",sum(r["state"]=="retry_exhausted" for r in data))
        if uncertain:
            st.warning("CRM outcome uncertain: no retry until authoritative receiver verification.")
            st.dataframe(uncertain)
            eligible=[r for r in uncertain if r["attempt_status"] in crm_sync.UNCERTAIN]
            if password and eligible:
                key,attempt,prior=st.selectbox("CRM attempt to verify",
                    [(r["id"],r["attempt"],r["attempt_status"]) for r in eligible],
                    format_func=lambda r: f"{r[0]} / attempt {r[1]} / {r[2]}")
                with st.form(f"crm-verify:{key}:{attempt}:{prior}"):
                    outcome=st.radio("Verified CRM receiver outcome",["received","not_received"])
                    external=st.text_input("Verified external CRM ID (only if received)",max_chars=256)
                    evidence=st.text_input("Non-sensitive CRM verification reference",max_chars=256)
                    confirmed=st.checkbox("I verified the CRM receiver and confirmed the previous sender is stopped")
                    if st.form_submit_button("Record verified CRM outcome"):
                        act(crm_sync.reconcile,db,key,attempt,prior,outcome,evidence,
                            external_id=external or None,sender_stopped=confirmed)
            elif not hosted:
                st.info("CRM reconciliation requires an operator password.")
        with st.expander("CRM attempt and verification history"):
            st.dataframe(crm_sync.attempts(db))
            st.dataframe(crm_sync.reconciliations(db))
        if hosted:
            st.info("Mock CRM only. No customer records leave this session.")
            if pending:
                key=st.selectbox("Synthetic case to synchronize",pending)
                if st.button("Sync to mock CRM"): act(public_demo.mock_crm,db,key)
        elif pending and password and os.environ.get("RELAY_CRM_URL"):
            key=st.selectbox("Case to synchronize",pending)
            consent=st.checkbox("Send synthetic case metadata to configured CRM")
            if st.button("Synchronize",disabled=not consent):
                try:
                    crm_sync.sync(db,key)
                    st.rerun()
                except crm_sync.SyncBlocked as exc:
                    st.session_state["crm_result"]=str(exc)
                    st.rerun()
                except Exception:
                    st.error("CRM attempt could not be finalized; refresh and verify receiver state before any retry.")
        else: st.info("Requires retry-eligible cases, operator password and configured CRM endpoint.")
    elif page=="Audit trail":
        st.caption("Transactional lifecycle events recorded after this feature was installed; not a tamper-proof security log.")
        st.dataframe(rows("SELECT * FROM case_events ORDER BY event_id DESC"))
    elif page=="AI quality":
        import evaluation_lab
        import decision_provenance as provenance
        report=evaluation_lab.baseline_report()
        st.caption("Frozen synthetic rule evaluation; not live-LLM or customer accuracy.")
        cols=st.columns(3)
        cols[0].metric("Rule accuracy",f"{report['accuracy']:.1%}")
        cols[1].metric("Macro F1",f"{report['macro_f1']:.3f}")
        cols[2].metric("Labeled examples",report["samples"])
        if report["gate"]["passed"]:
            st.success("Synthetic quality gate passed; customer validation still required.")
        else:
            st.warning("Quality gate NOT MET: target 95% accuracy and 90% recall per category.")
        st.subheader("Category metrics")
        st.dataframe([{"category":k,**v} for k,v in report["per_class"].items()])
        st.subheader("Confusion matrix — actual rows, predicted columns")
        st.dataframe([{"actual":k,**v} for k,v in report["confusion_matrix"].items()])
        st.subheader("Misclassified example IDs")
        st.dataframe(report["errors"])
        st.caption("Fixture SHA-256: "+report["sha256"])
        st.subheader("Candidate comparison — shadow mode")
        from shadow_evaluation import compare
        try:
            comparison=compare()
            decision_rows=[]
            for name,values in comparison["datasets"].items():
                old,new=values["incumbent"],values["candidate"]
                decision_rows.append({"dataset":name,"samples":old["samples"],
                    "incumbent accuracy":round(old["accuracy"]*100,1),
                    "candidate accuracy":round(new["accuracy"]*100,1),
                    "candidate macro F1":round(new["macro_f1"],3),
                    "candidate gate": "PASS" if new["gate"]["passed"] else "NOT MET"})
            st.dataframe(decision_rows)
            st.caption("Synthetic comparisons; the candidate never replaces the incumbent automatically.")
        except (OSError,ValueError):
            st.error("Candidate evaluation unavailable; check fixture integrity.")
        st.subheader("FDE Project 004 — AI release decision")
        if lc.shadow_paused():
            st.info("Operational shadow pause enabled for this process. Historical evidence is retained.")
        import json
        import release_gate
        capacity=st.slider("Priority review capacity (%)",0,100,30,step=5,
                           help="Percent of cases given expedited human review. All other cases still require normal human review.")
        try:
            packet=release_gate.run(capacity)
            if packet["synthetic_gate_passed"]:
                st.success("Synthetic gate met — controlled shadow validation only")
            else:
                st.warning("HOLD SHADOW ONLY — proposed customer release gate not met")
            st.caption("No production promotion. The current incumbent and mandatory human approval are unchanged.")
            decision_rows=[]
            replay_rows=[]
            category_rows=[]
            for name,d in packet["datasets"].items():
                decision_rows.append({"dataset":name,"samples":d["samples"],
                    "incumbent accuracy":f"{d['incumbent_accuracy']:.1%}",
                    "candidate accuracy":f"{d['candidate_accuracy']:.1%}",
                    "corrected errors":d["paired_corrected_errors"],"new errors":d["paired_new_errors"],
                    "gate":"PASS" if d["gate"]["passed"] else "HOLD",
                    "gate failures":", ".join(d["gate"]["failures"])})
                for category,r in d["per_category"].items():
                    category_rows.append({"dataset":name,"category":category,**r})
                r=d["review_replay"]
                replay_rows.append({"dataset":name,"priority slots":r["priority_slots"],
                    "all required reviews":r["total_required_reviews"],
                    "total candidate errors":r["candidate_errors"],
                    "FIFO errors identified":r["fifo"]["candidate_errors_in_priority"],
                    "prioritized errors identified":r["prediction_only_priority"]["candidate_errors_in_priority"],
                    "errors outside priority":r["prediction_only_priority"]["candidate_errors_outside_priority"]})
            st.dataframe(decision_rows)
            st.dataframe(category_rows)
            st.markdown("**Capacity-constrained review replay (synthetic)**")
            st.dataframe(replay_rows)
            st.caption("The comparator uses fixture order, not actual arrival time. Attention, disagreement and margin are prediction-time signals, not calibrated probabilities. Every case still requires review.")
            st.download_button("Download FDE release decision JSON",
                json.dumps(packet,indent=2,allow_nan=False),"relay-ai-release-decision.json","application/json")
            st.link_button("Read FDE Project 004 and rollout plan",
                "https://github.com/401kAlternate/fde/blob/main/docs/case-004-ai-release-decision.md")
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            st.error("Release evidence invalid or unavailable — HOLD SHADOW ONLY. No promotion.")
        st.subheader("Durable background queue")
        import job_queue
        st.write(job_queue.summary(db))
        st.caption("Optional same-host worker; queued/running/dead jobs do not block manual review. Never dispatches external notifications.")
        st.dataframe(job_queue.records(db))
        st.subheader("Persisted shadow predictions")
        shadows=lc.shadow_predictions(db)
        reviewed=[r for r in shadows if r["category"] is not None and r["reviewed_category"] is not None]
        st.metric("Reviewed shadow cases",len(reviewed))
        if reviewed:
            st.write({"incumbent_review_agreement":sum(x["incumbent_prediction"]==x["reviewed_category"] for x in reviewed)/len(reviewed),
                      "candidate_review_agreement":sum(x["category"]==x["reviewed_category"] for x in reviewed)/len(reviewed)})
        st.caption("Agreement is not ground-truth accuracy. Scores are similarities, not calibrated probabilities.")
        st.dataframe(shadows)
        st.subheader("Human-review provenance")
        metrics=provenance.metrics(db)
        st.write(metrics)
        st.caption("Agreement with human review is not ground-truth accuracy; unlinked reviews are excluded from AI agreement.")
        st.dataframe(provenance.suggestions(db))
        st.dataframe(provenance.decisions(db))
    elif page=="Impact lab":
        st.metric("Resolved cases",s["resolved"])
        st.metric("Resolution rate",f"{100*s['resolved']/max(1,s['pending']+s['routed']+s['resolved']):.1f}%")
        from sla import measure
        target=config["sla_hours"] if config else 24
        metrics=measure(rows("SELECT created,resolved,status FROM cases"),target)
        st.subheader(f"Resolution SLA — {target} hours")
        cols=st.columns(4)
        cols[0].metric("Met SLA",metrics["met"])
        cols[1].metric("Missed SLA",metrics["missed"])
        cols[2].metric("Overdue open cases",metrics["overdue"])
        cols[3].metric("SLA attainment","N/A" if metrics["attainment"] is None else f"{metrics['attainment']:.1f}%")
        st.caption("Current pilot target applied retrospectively to all cases.")
        st.subheader("Scenario economics — assumptions, not measured savings")
        volume=st.number_input("Monthly tickets",0,1000000,config["monthly_volume"] if config else 1000)
        before=st.number_input("Manual minutes per ticket",0.0,120.0,5.0)
        after=st.number_input("Assisted minutes per ticket",0.0,120.0,2.0)
        rate=st.number_input("Hourly labor cost (INR)",0.0,100000.0,500.0)
        cost=st.number_input("Monthly operating cost (INR)",0.0,10000000.0,1000.0)
        st.metric("Estimated monthly net savings (INR)",f"{volume*(before-after)/60*rate-cost:,.0f}")
    elif page=="Deployment & demo":
        st.write("Python • SQLite • Streamlit • human approval")
        st.link_button("Latest repository CI","https://github.com/401kAlternate/fde/actions/workflows/ci.yml")
        st.caption("Review the newest passing run and its scope; CI is not production certification.")
        st.subheader("Capacity benchmark — recorded local HTTP test")
        from pathlib import Path
        import json
        snapshot=Path(__file__).resolve().parent/"docs"/"benchmarks"/"2026-12-19-after-10000.json"
        if snapshot.exists():
            report=json.loads(snapshot.read_text(encoding="utf-8"))
            cols=st.columns(4)
            cols[0].metric("Resolved synthetic cases",report["acknowledged_resolutions"])
            cols[1].metric("Concurrent clients",report["concurrent_clients"])
            cols[2].metric("HTTP p95",f"{report['request_p95_ms']:.1f} ms")
            cols[3].metric("Lost acknowledged resolutions",report["integrity"]["lost_acknowledged_resolutions"])
            st.write("Local benchmark gate:", "PASS" if report["gate_passed"] else "NOT MET")
            st.caption(report["scope"]+". This is a saved result, not live hosting capacity.")
            st.download_button("Download benchmark evidence",snapshot.read_text(encoding="utf-8"),"capacity-benchmark.json","application/json")
        else:
            st.info("No full benchmark snapshot packaged with this version.")
        if st.button("Load three synthetic demo tickets"):
            from demo_scenario import load_samples
            act(public_demo.load_samples if hosted else load_samples,db)
        st.write("Demo: load tickets, approve in Review queue, resolve in Resolution desk, export outbox, inspect Impact lab.")
        st.warning("No individual customer authentication or verified production hosting. "
                   + ("Public sandbox uses mock receivers only. " if hosted else "Webhook delivery requires configuration. ")
                   + "Operator ownership is a label, not an authenticated individual account.")

if __name__ == '__main__':
    main()
