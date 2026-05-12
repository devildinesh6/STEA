# backend/rag/knowledge_base.py
# ============================================================
# Knowledge Base Manager — Smarter Design
#
# SECURITY DESIGN:
#   → Pulls ALL data from ServiceNow only
#   → Builds index IN MEMORY at startup ONCE
#   → Nothing written to disk ever
#   → Incremental sync every 6 hours
#   → ServiceNow = single source of truth
#
# PERFORMANCE DESIGN:
#   → Index built ONCE at startup (10-15 seconds)
#   → Per ticket search = milliseconds only
#   → Incremental updates (no full rebuild)
#   → Background thread for periodic sync
# ============================================================

import os
import re
import logging
import requests
import threading
import time
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
from rag.vector_store import VectorStore

load_dotenv()
logger = logging.getLogger(__name__)


class KnowledgeBase:
    """
    Manages in-memory knowledge base for RAG pipeline.

    Design Principles:
      1. Build index ONCE at startup
      2. Search uses existing index (no rebuild per ticket)
      3. Incremental sync every 6 hours
      4. Nothing ever written to disk
      5. ServiceNow = only data source

    Sources:
      → ServiceNow KB articles (IT knowledge base)
      → ServiceNow resolved tickets (historical patterns)
    """

    def __init__(self, sync_interval_hours=6):
        self.instance           = os.getenv("SNOW_INSTANCE")
        self.username           = os.getenv("SNOW_USERNAME")
        self.password           = os.getenv("SNOW_PASSWORD")
        self.it_kb_sys_id       = os.getenv("SNOW_IT_KB_SYS_ID")
        self.vector_store       = VectorStore()
        self.auth               = (self.username, self.password)
        self.headers            = {"Accept": "application/json"}
        self.is_built           = False
        self.sync_interval      = sync_interval_hours * 3600  # convert to seconds
        self.last_sync_time     = None
        self._sync_thread       = None
        self._stop_sync         = False

        # Track counts for monitoring
        self.kb_article_count   = 0
        self.ticket_count       = 0

    # ─────────────────────────────────────────
    # STARTUP - Called ONCE when service starts
    # ─────────────────────────────────────────

    def build_index(self):
        """
        Called ONCE at service startup.
        Builds complete in-memory RAG index.

        NOT called per ticket — index stays
        alive in memory between tickets!

        Performance:
          → Takes 10-15 seconds at startup
          → Per ticket search = milliseconds
        """
        print("\n🔄 Building Knowledge Base Index...")
        print("   (This runs ONCE at startup only)")
        print("=" * 50)

        start_time = time.time()

        # Step 1 - Fresh start
        self.vector_store.clear()
        print("✅ Vector store cleared (fresh start)")

        # Step 2 - Fetch and index KB articles
        kb_texts, kb_metadata = self._fetch_kb_articles()
        if kb_texts:
            self.vector_store.add_documents(kb_texts, kb_metadata)
            self.kb_article_count = len(kb_texts)
            print(f"✅ Indexed {len(kb_texts)} KB articles")

        # Step 3 - Fetch and index resolved tickets
        ticket_texts, ticket_metadata = self._fetch_resolved_tickets()
        if ticket_texts:
            self.vector_store.add_documents(
                ticket_texts,
                ticket_metadata
            )
            self.ticket_count = len(ticket_texts)
            print(f"✅ Indexed {len(ticket_texts)} resolved tickets")

        # Step 4 - Mark as ready + record sync time
        self.is_built       = True
        self.last_sync_time = datetime.now(timezone.utc)
        elapsed             = round(time.time() - start_time, 2)

        print("=" * 50)
        print(f"🎉 Knowledge Base Ready!")
        print(f"   Total documents : {self.vector_store.size}")
        print(f"   KB articles     : {self.kb_article_count}")
        print(f"   Past tickets    : {self.ticket_count}")
        print(f"   Build time      : {elapsed}s (startup only!)")
        print(f"   Per ticket cost : ~0ms (uses existing index)")
        print(f"   Storage         : IN MEMORY ONLY 🔐")
        print(f"   Next sync       : in {self.sync_interval//3600} hours")
        print("=" * 50)

    # ─────────────────────────────────────────
    # PERIODIC SYNC - Runs every 6 hours
    # ─────────────────────────────────────────

    def start_periodic_sync(self):
        """
        Starts background thread that syncs
        new data from ServiceNow every 6 hours.

        Why background thread?
          → Doesn't block main service
          → Tickets keep processing during sync
          → Sync happens silently in background

        What gets synced?
          → Only NEW resolved tickets
          → Only NEW KB articles
          → Not a full rebuild!
        """
        if self._sync_thread and self._sync_thread.is_alive():
            logger.info("Sync thread already running!")
            return

        self._stop_sync   = False
        self._sync_thread = threading.Thread(
            target = self._sync_loop,
            daemon = True   # Thread stops when main service stops
        )
        self._sync_thread.start()
        print(f"🔄 Periodic sync started (every {self.sync_interval//3600} hours)")

    def stop_periodic_sync(self):
        """Stop the background sync thread."""
        self._stop_sync = True
        print("⏹️  Periodic sync stopped")

    def _sync_loop(self):
        """
        Background loop that runs every 6 hours.
        Adds only NEW data incrementally.
        """
        while not self._stop_sync:
            # Wait for sync interval
            time.sleep(self.sync_interval)

            if self._stop_sync:
                break

            logger.info("Starting periodic sync...")
            print(f"\n🔄 Periodic sync starting... ({datetime.now(timezone.utc).strftime('%H:%M UTC')})")
            self.sync_new_tickets()
            print(f"✅ Periodic sync complete!")

    def sync_new_tickets(self):
        """
        Incremental sync — adds only NEW resolved
        tickets since last sync.

        Key insight:
          → We don't rebuild entire index
          → We only ADD new resolved tickets
          → Much faster than full rebuild
          → Index stays fresh without heavy load
        """
        if not self.last_sync_time:
            return

        # Format time for ServiceNow query
        # ServiceNow uses format: 2024-01-15 10:30:00
        since = self.last_sync_time.strftime("%Y-%m-%d %H:%M:%S")

        print(f"   Checking for new resolved tickets since {since}...")

        try:
            response = requests.get(
                f"{self.instance}/api/now/table/incident",
                auth    = self.auth,
                headers = self.headers,
                params  = {
                    # Only tickets resolved AFTER last sync
                    "sysparm_query"  : f"state=6^sys_updated_on>{since}",
                    "sysparm_limit"  : 50,
                    "sysparm_fields" : (
                        "sys_id,number,short_description,"
                        "description,category,close_notes"
                    )
                }
            )
            response.raise_for_status()
            new_tickets = response.json().get("result", [])

            if new_tickets:
                texts    = []
                metadata = []

                for ticket in new_tickets:
                    title       = ticket.get("short_description", "")
                    description = ticket.get("description", "")
                    resolution  = ticket.get("close_notes", "")
                    category    = ticket.get("category", "")

                    if not title:
                        continue

                    formatted_text = f"""
                        RESOLVED TICKET: {title}
                        Category: {category}
                        Description: {description}
                        Resolution: {resolution}
                    """.strip()

                    texts.append(formatted_text)
                    metadata.append({
                        "type"    : "resolved_ticket",
                        "id"      : ticket.get("number"),
                        "title"   : title,
                        "category": category,
                        "source"  : "servicenow_incident"
                    })

                # Add only new tickets to existing index
                # NO full rebuild! ✅
                self.vector_store.add_documents(texts, metadata)
                self.ticket_count += len(texts)
                print(f"   ✅ Added {len(texts)} new resolved tickets")
            else:
                print(f"   ✅ No new tickets since last sync")

            # Update sync time
            self.last_sync_time = datetime.now(timezone.utc)

        except Exception as e:
            logger.error(f"Sync failed: {e}")
            print(f"   ⚠️  Sync failed: {e}")

    # ─────────────────────────────────────────
    # INCREMENTAL ADD - Add single new article
    # ─────────────────────────────────────────

    def add_new_article(self, sys_id):
        """
        Add a single newly published KB article
        to existing index without full rebuild.

        Called when:
          → New KB article published in ServiceNow
          → Webhook triggers this method (Day 9)

        Args:
            sys_id: ServiceNow KB article sys_id
        """
        try:
            response = requests.get(
                f"{self.instance}/api/now/table/kb_knowledge/{sys_id}",
                auth    = self.auth,
                headers = self.headers,
                params  = {
                    "sysparm_fields": (
                        "sys_id,short_description,text,kb_category"
                    )
                }
            )
            response.raise_for_status()
            article = response.json().get("result", {})

            title         = article.get("short_description", "")
            clean_content = self._clean_html(article.get("text", ""))
            formatted     = f"KB ARTICLE: {title}\n{clean_content}"

            self.vector_store.add_document(
                text     = formatted,
                metadata = {
                    "type"  : "kb_article",
                    "id"    : sys_id,
                    "title" : title,
                    "source": "servicenow_kb"
                }
            )
            self.kb_article_count += 1
            print(f"✅ Added new KB article: {title}")

        except Exception as e:
            logger.error(f"Failed to add article {sys_id}: {e}")

    # ─────────────────────────────────────────
    # SEARCH - Used per ticket (milliseconds)
    # ─────────────────────────────────────────

    def search(self, query, top_k=3):
        """
        Search knowledge base for relevant documents.

        Performance:
          → Uses EXISTING in-memory index
          → No API call to ServiceNow
          → No index rebuild
          → Returns in milliseconds ✅

        Args:
            query  : New ticket text
            top_k  : Number of results

        Returns:
            list of relevant document texts
        """
        if not self.is_built:
            logger.warning("Index not built! Call build_index() first")
            return []

        return self.vector_store.search_text(query, top_k)

    def search_with_metadata(self, query, top_k=3):
        """Search and return results with metadata."""
        if not self.is_built:
            return []
        return self.vector_store.search(query, top_k)

    # ─────────────────────────────────────────
    # MONITORING
    # ─────────────────────────────────────────

    def get_status(self):
        """
        Returns current status of knowledge base.
        Used by health check endpoint.
        """
        return {
            "is_built"          : self.is_built,
            "total_documents"   : self.vector_store.size,
            "kb_articles"       : self.kb_article_count,
            "resolved_tickets"  : self.ticket_count,
            "last_sync"         : self.last_sync_time.isoformat()
                                  if self.last_sync_time else None,
            "next_sync_hours"   : self.sync_interval // 3600,
            "storage"           : "in-memory-only",
            "disk_writes"       : 0
        }

    # ─────────────────────────────────────────
    # PRIVATE HELPERS
    # ─────────────────────────────────────────

    def _fetch_kb_articles(self):
        """Fetch published KB articles from ServiceNow IT KB."""
        print("\n📚 Fetching KB articles from ServiceNow...")

        try:
            query = "workflow_state=published"
            if self.it_kb_sys_id:
                query += f"^kb_knowledge_base={self.it_kb_sys_id}"

            response = requests.get(
                f"{self.instance}/api/now/table/kb_knowledge",
                auth    = self.auth,
                headers = self.headers,
                params  = {
                    "sysparm_query"  : query,
                    "sysparm_limit"  : 100,
                    "sysparm_fields" : (
                        "sys_id,short_description,"
                        "text,kb_category"
                    )
                }
            )
            response.raise_for_status()
            articles = response.json().get("result", [])
            print(f"   Found {len(articles)} published KB articles")

            texts    = []
            metadata = []

            for article in articles:
                title         = article.get("short_description", "")
                clean_content = self._clean_html(
                    article.get("text", "")
                )
                formatted = f"""
KB ARTICLE: {title}
{clean_content}
                """.strip()

                texts.append(formatted)
                metadata.append({
                    "type"  : "kb_article",
                    "id"    : article.get("sys_id"),
                    "title" : title,
                    "source": "servicenow_kb"
                })

            return texts, metadata

        except Exception as e:
            logger.error(f"KB fetch failed: {e}")
            print(f"⚠️  KB fetch failed: {e}")
            return [], []

    def _fetch_resolved_tickets(self, limit=100):
        """Fetch resolved tickets from ServiceNow."""
        print("\n🎫 Fetching resolved tickets from ServiceNow...")

        try:
            response = requests.get(
                f"{self.instance}/api/now/table/incident",
                auth    = self.auth,
                headers = self.headers,
                params  = {
                    "sysparm_query"  : "state=6^active=false",
                    "sysparm_limit"  : limit,
                    "sysparm_fields" : (
                        "sys_id,number,short_description,"
                        "description,category,close_notes"
                    ),
                    "sysparm_orderby": "sys_updated_on"
                }
            )
            response.raise_for_status()
            tickets = response.json().get("result", [])
            print(f"   Found {len(tickets)} resolved tickets")

            texts    = []
            metadata = []

            for ticket in tickets:
                title       = ticket.get("short_description", "")
                description = ticket.get("description", "")
                resolution  = ticket.get("close_notes", "")
                category    = ticket.get("category", "")

                if not title:
                    continue

                formatted = f"""
RESOLVED TICKET: {title}
Category: {category}
Description: {description}
Resolution: {resolution}
                """.strip()

                texts.append(formatted)
                metadata.append({
                    "type"    : "resolved_ticket",
                    "id"      : ticket.get("number"),
                    "title"   : title,
                    "category": category,
                    "source"  : "servicenow_incident"
                })

            return texts, metadata

        except Exception as e:
            logger.error(f"Ticket fetch failed: {e}")
            print(f"⚠️  Ticket fetch failed: {e}")
            return [], []

    def _clean_html(self, html_text):
        """Remove HTML tags from ServiceNow content."""
        if not html_text:
            return ""
        clean = re.sub(r'<[^>]+>', ' ', html_text)
        clean = re.sub(r'\s+', ' ', clean).strip()
        return clean

    @property
    def size(self):
        """Total documents in knowledge base."""
        return self.vector_store.size