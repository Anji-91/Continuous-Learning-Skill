import asyncio
import logging
from typing import Dict, Any, List, Optional
from .event_bus import event_bus
from .task_bidder import get_task_bidder
from .resource_auction import get_resource_auction, ResourceBid
from .consensus import get_consensus_engine, DecisionType

logger = logging.getLogger("cos.orchestrator.meta")

class MetaOrchestrator:
    """
    The central intelligence router. It subscribes to events, dynamically instantiates
    agents, and evaluates execution graphs rather than relying on static chains.
    Enhanced with Swarm mode (asynchronous multi-agent execution), persistent goals,
    task bidding for agent specialization (Phase 1),
    and cognitive tiers, resource auctions, consensus voting (Phase 2).
    """
    def __init__(self):
        self.active_graphs = {}
        self.persistent_goals = []
        self.agent_registry: Dict[str, Any] = {}  # Track active agents
        self.task_bidder = get_task_bidder()  # Phase 1 integration
        
        # Phase 2: Resource management and consensus
        self.resource_auction = get_resource_auction()
        self.consensus_engine = get_consensus_engine()
        
        # Phase 2: Cognitive systems
        from core.systems.cognitive_systems import get_cognitive_selector
        self.cognitive_selector = get_cognitive_selector()
        
        logger.info("MetaOrchestrator initialized with Phase 2 capabilities")

    async def initialize(self):
        await event_bus.subscribe("cos.event.cognition.intent_received", self.handle_intent)
        await event_bus.subscribe("cos.event.execution.failed", self.handle_failure)
        await event_bus.subscribe("cos.event.execution.success", self.handle_success)
        await event_bus.subscribe("cos.event.environment.alert", self.handle_environment_alert)
        await event_bus.subscribe("cos.event.bidding.bid", self.handle_agent_bid)
        logger.info("Meta-Orchestrator initialized and listening to Event Bus.")

    def add_persistent_goal(self, goal: str):
        self.persistent_goals.append(goal)
        logger.info(f"Persistent goal added: {goal}")
    
    def register_agent(self, agent_id: str, agent):
        """Register an agent for task bidding."""
        self.agent_registry[agent_id] = agent
        logger.debug(f"Agent registered: {agent_id}")
    
    def unregister_agent(self, agent_id: str):
        """Unregister an agent."""
        if agent_id in self.agent_registry:
            del self.agent_registry[agent_id]
            logger.debug(f"Agent unregistered: {agent_id}")

    async def handle_intent(self, payload: Dict[str, Any]):
        logger.info(f"Orchestrator received intent: {payload.get('intent')}")
        
        # Phase 1: Task bidding instead of static routing
        task_type = payload.get('task_type', 'general')
        domain = payload.get('domain', 'general')
        complexity = payload.get('complexity', 5)
        
        # Request bids from capable agents
        winning_agent_id = await self._request_bids_for_task(
            task_type=task_type,
            domain=domain,
            complexity=complexity,
            intent_payload=payload
        )
        
        if winning_agent_id:
            logger.info(f"Task assigned to {winning_agent_id} via bidding system")
            await event_bus.emit("cos.event.task.assigned", {
                "agent_id": winning_agent_id,
                "task_payload": payload
            })
        else:
            # Fallback to legacy swarm mode if no bids received
            logger.warning("No agents bid for task; falling back to swarm mode")
            if payload.get("swarm_mode", False):
                await self.dispatch_swarm(payload)
            else:
                await event_bus.emit("cos.event.agent.spawn", "PLANNER", payload)

    async def _request_bids_for_task(self, task_type: str, domain: str, 
                                     complexity: int, intent_payload: Dict) -> Optional[str]:
        """
        Phase 1: Request bids from agents for a task, select winner.
        
        Args:
            task_type: Type of task
            domain: Primary domain
            complexity: Task complexity (1-10)
            intent_payload: Full intent payload
        
        Returns:
            Winning agent ID or None
        """
        task_intent = {
            'task_type': task_type,
            'domain': domain,
            'complexity': complexity
        }
        
        bids = []
        
        # Collect bids from all registered agents
        for agent_id, agent in self.agent_registry.items():
            if not hasattr(agent, 'profile'):
                continue
            
            bid = self.task_bidder.calculate_bid(
                agent_id=agent_id,
                agent_profile=agent.profile,
                task_intent=task_intent,
                available_agents={aid: 0 for aid in self.agent_registry.keys()}  # Simplified load
            )
            bids.append(bid)
            
            # Emit bid event for visibility
            await event_bus.emit("cos.event.bidding.bid", bid.to_dict())
        
        if not bids:
            logger.warning(f"No agents available to bid for task: {task_type}")
            return None
        
        # Wait briefly for all bids to be collected
        await asyncio.sleep(self.task_bidder.BID_WAIT_TIME_MS / 1000.0)
        
        # Select winner
        winning_agent_id, award_info = self.task_bidder.select_winning_agent(bids)
        
        if winning_agent_id:
            # Record bid outcome
            for bid in bids:
                self.task_bidder.record_bid(
                    bid=bid,
                    won=(bid.agent_id == winning_agent_id),
                    task_type=task_type,
                    task_id=intent_payload.get('task_id', 'unknown')
                )
            
            # Emit award event
            await event_bus.emit("cos.event.bidding.awarded", award_info)
        
        return winning_agent_id

    async def dispatch_swarm(self, payload: Dict[str, Any]):
        """Asynchronously dispatches multiple specialized agents to tackle a complex task."""
        logger.info("Dispatching Hive Mind Swarm for complex task execution...")
        tasks = [
            event_bus.emit("cos.event.agent.spawn", "PLANNER", payload),
            event_bus.emit("cos.event.agent.spawn", "ARCHITECT", payload),
            event_bus.emit("cos.event.agent.spawn", "CODER", payload),
            event_bus.emit("cos.event.agent.spawn", "CRITIC", payload)
        ]
        # Execute asynchronously
        await asyncio.gather(*tasks)
        logger.info("Swarm dispatched successfully.")

    async def handle_failure(self, payload: Dict[str, Any]):
        logger.warning(f"Orchestrator detected failure: {payload.get('error')}")
        
        # Phase 1: Update trust score for failed agent
        agent_id = payload.get('agent_id')
        if agent_id and agent_id in self.agent_registry:
            agent = self.agent_registry[agent_id]
            if hasattr(agent, 'update_trust_from_result'):
                agent.update_trust_from_result({
                    'success': False,
                    'error_type': payload.get('error_type', 'unknown'),
                    'domain': payload.get('domain')
                })
        
        # Route failure context to a critic/recovery agent for auto-healing
        await event_bus.emit("cos.event.agent.spawn", "CRITIC", payload)

    async def handle_success(self, payload: Dict[str, Any]):
        logger.info("Orchestrator detected task success. Triggering Skill Extractor for Long-Term Memory.")
        
        # Phase 1: Update trust score and record task outcome for winning agent
        agent_id = payload.get('agent_id')
        if agent_id and agent_id in self.agent_registry:
            agent = self.agent_registry[agent_id]
            if hasattr(agent, 'update_trust_from_result'):
                agent.update_trust_from_result({
                    'success': True,
                    'domain': payload.get('domain'),
                    'token_cost': payload.get('token_cost', 0)
                })
            
            if hasattr(agent, 'record_task_outcome'):
                agent.record_task_outcome(
                    task_id=payload.get('task_id', 'unknown'),
                    task_type=payload.get('task_type', 'unknown'),
                    domain=payload.get('domain', 'general'),
                    success=True,
                    token_cost=payload.get('token_cost', 0)
                )
            
            # Phase 2: Call reflection hook
            if hasattr(agent, 'on_reflection'):
                reflection = await agent.on_reflection(payload)
                logger.info(f"Agent {agent_id} reflection: {reflection.get('insights')}")
                
                # Phase 2: Persist learning
                if hasattr(agent, 'on_learning'):
                    await agent.on_learning(
                        task_id=payload.get('task_id', 'unknown'),
                        domain=payload.get('domain', 'general'),
                        success=True
                    )
            
            # Phase 2: Refund unused tokens to auction pool
            unused_tokens = payload.get('unused_tokens', 0)
            if unused_tokens > 0:
                self.resource_auction.refund_unused_tokens(agent_id, unused_tokens)
        
        # Trigger self-improvement loop
        await event_bus.emit("cos.event.agent.spawn", "SKILL_EXTRACTOR", payload)

    async def handle_environment_alert(self, payload: Dict[str, Any]):
        logger.warning(f"Environment Alert from Patrol/Red Team: {payload.get('alert')}")
        # Re-route to the planner or coder to proactively fix
        await event_bus.emit("cos.event.agent.spawn", "CODER", {"task": "Fix environment alert", "context": payload})
    
    async def handle_agent_bid(self, payload: Dict[str, Any]):
        """Handle incoming agent bids (Phase 1)."""
        logger.debug(f"Received bid from {payload.get('agent_id')}: score {payload.get('bid_score'):.3f}")
    
    # ============ Phase 2: Advanced Orchestration Methods ============
    
    async def request_resource_auction(self, resource_type: str = 'tokens',
                                      available_amount: Optional[int] = None) -> Dict[str, int]:
        """
        Trigger resource auction when system is under load.
        
        Args:
            resource_type: 'tokens' or 'parallel_slots'
            available_amount: Amount available for auction
        
        Returns:
            Dict[agent_id -> allocated_amount]
        """
        if not self.resource_auction.is_resource_constrained():
            logger.debug("System not resource constrained; skipping auction")
            return {}
        
        logger.info(f"Triggering {resource_type} auction due to resource constraint")
        
        # Collect bids from all agents
        bids = []
        for agent_id, agent in self.agent_registry.items():
            if not hasattr(agent, 'profile'):
                continue
            
            # Create bid based on agent's urgency and trust
            trust = agent.profile.trust_score if hasattr(agent, 'profile') else 0.5
            bid = ResourceBid(
                agent_id=agent_id,
                resource_type=resource_type,
                amount_requested=1000 if resource_type == 'tokens' else 2,
                bid_price=trust * 0.8,  # High-trust agents bid more
                urgency=0.6  # Default urgency
            )
            bids.append(bid)
        
        # Run auction
        allocations = self.resource_auction.trigger_auction(bids, resource_type, available_amount)
        
        return allocations
    
    async def request_consensus(self, decision_type: DecisionType, question: str,
                               options: List[str], voter_roles: List[str] = None) -> Optional[Dict]:
        """
        Request consensus decision from agents.
        Used for critical decisions benefiting from multi-perspective analysis.
        
        Args:
            decision_type: Type of decision (ARCHITECTURE, SECURITY, etc.)
            question: Question being decided
            options: Available options
            voter_roles: Agent types to include in voting (default: CRITIC, OBSERVER, REFLECTION)
        
        Returns:
            Dict with consensus result or None
        """
        if voter_roles is None:
            voter_roles = ['CRITIC', 'OBSERVER', 'REFLECTION']
        
        # Collect eligible voters
        voters = [
            (agent_id, agent)
            for agent_id, agent in self.agent_registry.items()
            if hasattr(agent, 'agent_type') and agent.agent_type in voter_roles
        ]
        
        if len(voters) < 2:
            logger.warning(f"Insufficient voters for consensus: {len(voters)}")
            return None
        
        logger.info(f"Requesting consensus: {question} from {len(voters)} agents")
        
        decision_id = f"dec_{len(self.agent_registry)}"
        result = await self.consensus_engine.request_consensus(
            decision_id=decision_id,
            decision_type=decision_type,
            question=question,
            options=options,
            voting_agents=voters
        )
        
        if result:
            logger.info(f"Consensus reached: {result.chosen_option} (confidence={result.confidence:.2f})")
            await event_bus.emit("cos.event.consensus.decision", {
                'decision_id': decision_id,
                'decision_type': decision_type.value,
                'chosen_option': result.chosen_option,
                'confidence': result.confidence
            })
        
        return result.to_dict() if result else None
    
    async def handle_cognitive_tier_selection(self, agent_id: str, task: Dict) -> str:
        """
        Determine cognitive tier (Reflex vs Strategic) for an agent on a task.
        
        Args:
            agent_id: Agent identifier
            task: Task description
        
        Returns:
            Tier name: 'reflex', 'strategic', or 'coupled'
        """
        if agent_id not in self.agent_registry:
            return 'strategic'  # Default fallback
        
        agent = self.agent_registry[agent_id]
        if hasattr(agent, 'select_cognitive_tier'):
            tier = await agent.select_cognitive_tier(task)
            logger.debug(f"Agent {agent_id} selected tier: {tier}")
            return tier
        
        return 'strategic'

meta_orchestrator = MetaOrchestrator()
