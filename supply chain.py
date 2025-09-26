import streamlit as st
import hashlib
import json
import time
from typing import List, Dict, Any, Optional

# -----------------------
# Blockchain Core Classes
# -----------------------

class SupplyChainBlockchain:
    """
    Blockchain designed to track product journeys (transactions/receipts) across a supply chain.
    """
    def __init__(self):
        self.chain: List[Dict[str, Any]] = []
        self.pending_receipts: List[Dict[str, Any]] = []
        # Create the genesis block
        self.new_block(proof=1, previous_hash="1")

    @staticmethod
    def hash(block: Dict[str, Any]) -> str:
        """
        Create SHA-256 hash of a block. 
        It excludes the 'hash' field before calculating the hash for security.
        """
        block_copy = block.copy()
        block_copy.pop("hash", None)
        block_string = json.dumps(block_copy, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

    @property
    def last_block(self) -> Dict[str, Any]:
        return self.chain[-1]
    
    # ------------------
    # Mining/Proof of Work
    # ------------------
    
    @staticmethod
    def proof_of_work(last_proof: int) -> int:
        """
        Simple Proof of Work Algorithm:
        Find a number 'proof' such that hash(last_proof, proof) starts with 4 zeros.
        """
        proof = 0
        while SupplyChainBlockchain.valid_proof(last_proof, proof) is False:
            proof += 1
        return proof

    @staticmethod
    def valid_proof(last_proof: int, proof: int) -> bool:
        """
        Validates the Proof: checks if hash(last_proof, proof) contains 4 leading zeros.
        """
        guess = f'{last_proof}{proof}'.encode()
        guess_hash = hashlib.sha256(guess).hexdigest()
        return guess_hash[:4] == "0000"

    # ------------------
    # Block & Receipt Management
    # ------------------

    def new_block(self, proof: int, previous_hash: Optional[str] = None) -> Dict[str, Any]:
        """
        Adds a new block to the chain with all pending supply chain receipts.
        
        :param proof: The proof given by the Proof of Work algorithm.
        :param previous_hash: Hash of the previous Block.
        :return: The new Block dictionary.
        """
        block_receipts = [tx.copy() for tx in self.pending_receipts]
        
        block: Dict[str, Any] = {
            "index": len(self.chain) + 1,
            "timestamp": time.time(),
            "receipts": block_receipts,
            "proof": proof,
            "previous_hash": previous_hash or self.hash(self.last_block),
        }
        
        self.pending_receipts = []  # Clear the pending list
        block["hash"] = self.hash(block)
        self.chain.append(block)
        return block

    def new_receipt(self, product_id: str, role: str, action: str, details: Dict[str, Any]) -> None:
        """
        Records a new supply chain event/action as a pending receipt.
        
        :param product_id: The unique identifier of the product (e.g., MANGO-001).
        :param role: The entity performing the action (e.g., Farmer, Wholesaler).
        :param action: The specific event (e.g., Harvested, Shipped, Sold).
        :param details: A dictionary of additional data (e.g., location, temperature).
        """
        receipt_id = hashlib.sha256(
            f"{product_id}{role}{action}{time.time()}".encode()
        ).hexdigest()[:10]  # Unique ID for the receipt/transaction
        
        receipt = {
            "product_id": product_id,
            "role": role,
            "action": action,
            "details": details,
            "receipt_id": receipt_id,
            "timestamp": time.time()
        }
        self.pending_receipts.append(receipt)

    # ------------------
    # Verification and Traceability
    # ------------------

    def is_chain_valid(self) -> bool:
        """Checks the blockchain's integrity."""
        for i in range(1, len(self.chain)):
            prev = self.chain[i - 1]
            curr = self.chain[i]
            
            # Check Hash Link, Current Block Hash, and Proof of Work
            if curr["previous_hash"] != prev["hash"] or \
               curr["hash"] != self.hash(curr) or \
               not self.valid_proof(prev["proof"], curr["proof"]):
                return False
                
        return True

    def track_product_journey(self, product_id: str) -> List[Dict[str, Any]]:
        """
        Queries the ledger to trace the entire journey of a specific product.
        """
        journey = []
        for block in self.chain:
            for receipt in block["receipts"]:
                if receipt.get("product_id") == product_id:
                    journey.append({
                        "Block_Index": block["index"],
                        "Role": receipt["role"],
                        "Action": receipt["action"],
                        "Details": receipt["details"],
                        "Timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(receipt["timestamp"]))
                    })
        return journey


# -----------------------
# Streamlit App Interface
# -----------------------

st.set_page_config(page_title="🥭 Blockchain Supply Chain Tracker", layout="wide")

# Initialize blockchain in session state
if "blockchain" not in st.session_state:
    st.session_state.blockchain = SupplyChainBlockchain()

bc: SupplyChainBlockchain = st.session_state.blockchain

st.title("🔗 Blockchain-based Supply Chain Tracker")
st.markdown("---")

# Display chain info
col1, col2, col3 = st.columns(3)
col1.metric("Chain Length", len(bc.chain))
col2.metric("Pending Receipts", len(bc.pending_receipts))
col3.metric("Is Chain Valid?", "✅ Yes" if bc.is_chain_valid() else "❌ No")
st.markdown("---")

# --- Record Receipt (Transaction) ---
st.header("➕ Record Supply Chain Event (Create Receipt)")
with st.form("receipt_form", clear_on_submit=False):
    st.subheader("1. Product Details")
    product_id_input = st.text_input("Product ID (e.g., MANGO-001)")
    
    st.subheader("2. Role and Action")
    role_input = st.selectbox("Role", ["Farmer", "Wholesaler", "Distributor", "Retailer"])
    action_input = st.text_input("Action (e.g., Harvested, Shipped, Inspected)")
    
    st.subheader("3. Logistical Details (JSON/Dict Format)")
    details_input = st.text_area("Details (e.g., {'location': 'Farm X', 'temp': '10C', 'qty': 500})", height=100)
    
    # Use separate buttons for adding receipt and mining block
    col_receipt, col_mine = st.columns(2)
    add_receipt_button = col_receipt.form_submit_button("Add Receipt to Pool")
    mine_block_button = col_mine.form_submit_button("Mine New Block (Finalize Stage)")

# Handle Add Receipt
if add_receipt_button:
    try:
        details_dict = json.loads(details_input or "{}") # Allow empty details
        if not product_id_input or not action_input:
            st.error("Product ID and Action are required to add a receipt.")
        else:
            bc.new_receipt(product_id_input, role_input, action_input, details_dict)
            st.success(f"✅ Receipt added to the pending pool for **{product_id_input}**.")
    except json.JSONDecodeError:
        st.error("Invalid JSON format in the Details field. Please check your syntax.")

# Handle Mine Block
if mine_block_button:
    if len(bc.pending_receipts) == 0:
        st.warning("No pending receipts to mine! Add transactions first.")
    else:
        with st.spinner(f"Mining new block with {len(bc.pending_receipts)} receipts..."):
            last_proof = bc.last_block['proof']
            new_proof = bc.proof_of_work(last_proof)
            block = bc.new_block(proof=new_proof)
            
        st.success(f"🎉 Block successfully MINED! Index: **{block['index']}**.")
        st.balloons()
        # Rerun to update the metrics and explorer
        st.experimental_rerun()


# --- Track Product Journey (Customer/Auditor View) ---
st.header("🔍 Track Product Journey (Traceability)")
product_track_input = st.text_input("Enter Product ID to Track (e.g., MANGO-001)")
if st.button("Trace Product Journey"):
    if product_track_input:
        journey = bc.track_product_journey(product_track_input)
        if journey:
            st.subheader(f"Full Journey for Product ID: {product_track_input}")
            for step in journey:
                with st.expander(f"Block {step['Block_Index']} | **{step['Role']}** : {step['Action']}", expanded=False):
                    st.write(f"**Timestamp:** {step['Timestamp']}")
                    st.write("**Details/Receipt Body:**")
                    st.json(step['Details'])
            
            st.success(f"Trace completed! Found {len(journey)} checkpoints for this product.")
        else:
            st.error(f"❌ No journey found for Product ID: {product_track_input}. It may not be on the chain yet.")
    else:
        st.warning("Please enter a Product ID to track.")

# --- Blockchain Explorer ---
st.markdown("---")
st.header("📜 Blockchain Explorer")
for block in reversed(bc.chain):
    readable_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(block["timestamp"]))
    
    with st.expander(f"Block {block['index']} | Receipts: {len(block.get('receipts', []))} | Mined At: {readable_time}", expanded=False):
        st.code(f"Proof of Work: {block['proof']}")
        st.code(f"Previous Hash:\n{block.get('previous_hash', 'N/A')}")
        st.code(f"Block Hash:\n{block.get('hash', 'N/A')}")
        
        st.subheader("Receipts/Transactions in this Block")
        st.json(block.get("receipts", []))