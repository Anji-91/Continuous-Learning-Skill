"""
Resource Auction System
Manages competitive bidding for limited resources (tokens, parallel slots).
Agents compete for extra tokens when system is under load.
"""

import logging
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger("cos.orchestrator.resource_auction")


@dataclass
class ResourceBid:
    """Represents an agent's bid for extra resources."""
    agent_id: str
    resource_type: str  # 'tokens', 'parallel_slots', 'memory'
    amount_requested: int
    bid_price: float  # trust_score * weight (agents pay with reputation)
    urgency: float  # 0.0-1.0
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()


class ResourceAuction:
    """
    Manages resource allocation through competitive auctions.
    When system is under load, agents bid for extra resources.
    """
    
    def __init__(self, base_token_pool: int = 50000, max_parallel_tasks: int = 5):
        """
        Initialize resource auction system.
        
        Args:
            base_token_pool: Total tokens available per cycle
            max_parallel_tasks: Maximum concurrent tasks
        """
        self.base_token_pool = base_token_pool
        self.remaining_tokens = base_token_pool
        self.max_parallel_tasks = max_parallel_tasks
        self.current_parallel_count = 0
        
        self.auction_history: List[Dict] = []
        self.agent_allocations: Dict[str, int] = {}  # agent_id -> allocated tokens
        self.agent_parallel_slots: Dict[str, int] = {}  # agent_id -> parallel slots granted
        
        logger.info(f"ResourceAuction initialized: {base_token_pool} tokens, {max_parallel_tasks} parallel slots")
    
    def is_resource_constrained(self, load_threshold: float = 0.7) -> bool:
        """
        Check if system is under resource constraint.
        
        Args:
            load_threshold: Threshold ratio for triggering auctions (0.0-1.0)
        
        Returns:
            True if remaining_tokens < (base * threshold)
        """
        return self.remaining_tokens < (self.base_token_pool * load_threshold)
    
    def trigger_auction(self, bids: List[ResourceBid], 
                       resource_type: str = 'tokens',
                       available_amount: Optional[int] = None) -> Dict[str, int]:
        """
        Run auction to allocate limited resources.
        
        Args:
            bids: List of ResourceBid objects from agents
            resource_type: Type of resource ('tokens', 'parallel_slots')
            available_amount: Amount available for auction (uses remaining if None)
        
        Returns:
            Dict[agent_id -> allocated_amount]
        """
        if not bids:
            return {}
        
        # Determine available amount
        if available_amount is None:
            if resource_type == 'tokens':
                available_amount = int(self.remaining_tokens * 0.2)  # Auction 20% of remaining
            else:
                available_amount = max(0, self.max_parallel_tasks - self.current_parallel_count)
        
        logger.info(f"Triggering {resource_type} auction: {available_amount} available for {len(bids)} bidders")
        
        # Filter bids for this resource type
        relevant_bids = [b for b in bids if b.resource_type == resource_type]
        
        if not relevant_bids:
            return {}
        
        # Sort by bid_price (higher = more willing to pay), then by urgency
        relevant_bids.sort(
            key=lambda b: (b.bid_price, b.urgency),
            reverse=True
        )
        
        # Allocate resources
        allocations = {}
        remaining = available_amount
        
        for bid in relevant_bids:
            if remaining <= 0:
                break
            
            # Allocate up to requested amount, but not more than remaining
            allocation = min(bid.amount_requested, remaining)
            
            if allocation > 0:
                allocations[bid.agent_id] = allocation
                remaining -= allocation
                
                # Update internal state
                if resource_type == 'tokens':
                    self.agent_allocations[bid.agent_id] = \
                        self.agent_allocations.get(bid.agent_id, 0) + allocation
                    self.remaining_tokens -= allocation
                elif resource_type == 'parallel_slots':
                    self.agent_parallel_slots[bid.agent_id] = \
                        self.agent_parallel_slots.get(bid.agent_id, 0) + allocation
                    self.current_parallel_count += allocation
        
        # Record auction
        self._record_auction(resource_type, relevant_bids, allocations, available_amount)
        
        logger.info(f"Auction complete: {len(allocations)} agents allocated, "
                   f"{available_amount - remaining} {resource_type} granted")
        
        return allocations
    
    def get_agent_token_budget(self, agent_id: str, base_budget: int = 4096) -> int:
        """
        Get total token budget for an agent (base + auctioned).
        
        Args:
            agent_id: Agent identifier
            base_budget: Base token allocation per task
        
        Returns:
            Total token budget
        """
        auctioned = self.agent_allocations.get(agent_id, 0)
        return base_budget + auctioned
    
    def get_agent_parallel_slots(self, agent_id: str, base_slots: int = 1) -> int:
        """
        Get parallel task slots for an agent (base + auctioned).
        
        Args:
            agent_id: Agent identifier
            base_slots: Base parallel slots (usually 1)
        
        Returns:
            Total parallel slots
        """
        auctioned = self.agent_parallel_slots.get(agent_id, 0)
        return base_slots + auctioned
    
    def refund_unused_tokens(self, agent_id: str, unused_tokens: int) -> bool:
        """
        Refund unused tokens from completed task back to pool.
        
        Args:
            agent_id: Agent identifier
            unused_tokens: Number of tokens not used
        
        Returns:
            True if successful
        """
        if unused_tokens < 0:
            logger.warning(f"Invalid unused_tokens: {unused_tokens}")
            return False
        
        self.remaining_tokens += unused_tokens
        self.remaining_tokens = min(self.remaining_tokens, self.base_token_pool)
        
        if unused_tokens > 0:
            logger.debug(f"Refunded {unused_tokens} tokens from {agent_id}, "
                        f"pool now: {self.remaining_tokens}/{self.base_token_pool}")
        
        return True
    
    def release_parallel_slot(self, agent_id: str) -> bool:
        """
        Release a parallel task slot when task completes.
        
        Args:
            agent_id: Agent identifier
        
        Returns:
            True if successful
        """
        current = self.agent_parallel_slots.get(agent_id, 0)
        
        if current > 0:
            self.agent_parallel_slots[agent_id] = current - 1
            self.current_parallel_count = max(0, self.current_parallel_count - 1)
            logger.debug(f"Released parallel slot from {agent_id}, "
                        f"now: {self.current_parallel_count}/{self.max_parallel_tasks}")
            return True
        
        return False
    
    def get_auction_summary(self) -> Dict:
        """
        Get summary of auction activity.
        
        Returns:
            Dict with resource allocation stats
        """
        return {
            'total_token_pool': self.base_token_pool,
            'remaining_tokens': self.remaining_tokens,
            'tokens_allocated_to_agents': dict(self.agent_allocations),
            'parallel_slots_used': self.current_parallel_count,
            'max_parallel_slots': self.max_parallel_tasks,
            'auctions_conducted': len(self.auction_history),
            'is_constrained': self.is_resource_constrained()
        }
    
    def _record_auction(self, resource_type: str, bids: List[ResourceBid],
                       allocations: Dict[str, int], total_available: int):
        """Record auction for analytics."""
        self.auction_history.append({
            'timestamp': datetime.now().isoformat(),
            'resource_type': resource_type,
            'bidders': len(bids),
            'winners': len(allocations),
            'total_available': total_available,
            'total_allocated': sum(allocations.values()),
            'allocations': allocations.copy()
        })
        
        # Keep only recent history
        if len(self.auction_history) > 1000:
            self.auction_history = self.auction_history[-1000:]


# Global singleton
_auction_instance: Optional[ResourceAuction] = None


def get_resource_auction(base_token_pool: int = 50000,
                        max_parallel: int = 5) -> ResourceAuction:
    """Get or create global ResourceAuction instance."""
    global _auction_instance
    if _auction_instance is None:
        _auction_instance = ResourceAuction(base_token_pool, max_parallel)
    return _auction_instance
