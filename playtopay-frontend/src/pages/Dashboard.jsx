import React, { useEffect, useState } from "react";

const Dashboard = () => {
  const merchantId = 4;

  const [balance, setBalance] = useState({
    total_balance: 0,
    held_balance: 0,
    available_balance: 0,
  });

  const [payouts, setPayouts] = useState([]);
  const [amount, setAmount] = useState("");
  const [loading, setLoading] = useState(false);

  const format = (value) => (value ? value / 100 : 0);

  const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

  // 🔄 Fetch Balance
  const fetchBalance = async () => {
    const res = await fetch(`${API_BASE_URL}/api/v1/balance/${merchantId}`);
    const data = await res.json();
    setBalance(data);
  };

  // 🔄 Fetch Payouts
  const fetchPayouts = async () => {
    const res = await fetch(`${API_BASE_URL}/api/v1/payouts/${merchantId}`);
    const data = await res.json();
    setPayouts(data);
  };

  // 💸 Create Payout
  const createPayout = async () => {
    if (!amount || parseInt(amount) <= 0) {
      alert("Enter valid amount");
      return;
    }

    if (parseInt(amount) * 100 > balance.available_balance) {
      alert("Amount exceeds available balance");
      return;
    }

    try {
      setLoading(true);

      const res = await fetch(`${API_BASE_URL}/api/v1/payouts`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Idempotency-Key": Date.now().toString(),
        },
        body: JSON.stringify({
          merchant_id: merchantId,
          amount_paise: parseInt(amount) * 100,
        }),
      });

      const data = await res.json();

      if (data.error) {
        alert(data.error);
        return;
      }

      setAmount("");
      fetchBalance();
      fetchPayouts();

    } catch (err) {
      console.error(err);
      alert("Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBalance();
    fetchPayouts();

    const interval = setInterval(() => {
      fetchBalance();
      fetchPayouts();
    }, 3000);

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="min-h-screen bg-gray-100 p-6">
      <h1 className="text-3xl font-bold mb-6">PlayToPay Dashboard</h1>

      {/* Balance Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <div className="bg-white p-5 rounded-2xl shadow">
          <p className="text-gray-500">Total Balance</p>
          <h2 className="text-2xl font-bold">₹{format(balance.total_balance)}</h2>
        </div>

        <div className="bg-white p-5 rounded-2xl shadow">
          <p className="text-gray-500">Held Balance</p>
          <h2 className="text-2xl font-bold text-yellow-600">
            ₹{format(balance.held_balance)}
          </h2>
        </div>

        <div className="bg-white p-5 rounded-2xl shadow">
          <p className="text-gray-500">Available Balance</p>
          <h2 className="text-2xl font-bold text-green-600">
            ₹{format(balance.available_balance)}
          </h2>
        </div>
      </div>

      {/* Payout Form */}
      <div className="bg-white p-6 rounded-2xl shadow mb-6">
        <h2 className="text-xl font-semibold mb-4">Request Payout</h2>

        <div className="flex gap-4">
          <input
            type="number"
            placeholder="Enter amount (₹)"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            className="border p-2 rounded w-full"
          />

          <button
            onClick={createPayout}
            disabled={loading || balance.available_balance <= 0}
            className={`px-4 py-2 rounded ${
              loading || balance.available_balance <= 0
                ? "bg-gray-400"
                : "bg-blue-600 text-white"
            }`}
          >
            {loading ? "Processing..." : "Request"}
          </button>
        </div>

        {balance.available_balance === 0 && (
          <p className="text-red-500 mt-2">
            No available balance for payout
          </p>
        )}
      </div>

      {/* Payout Table */}
      <div className="bg-white p-6 rounded-2xl shadow">
        <h2 className="text-xl font-semibold mb-4">Payout History</h2>

        <table className="w-full text-left">
          <thead>
            <tr className="border-b">
              <th className="p-2">Amount</th>
              <th className="p-2">Status</th>
              <th className="p-2">Date</th>
            </tr>
          </thead>

          <tbody>
            {payouts.map((p) => (
              <tr key={p.id} className="border-b">
                <td className="p-2">₹{p.amount_paise / 100}</td>

                <td className="p-2">
                  <span
                    className={`px-2 py-1 rounded text-sm ${
                      p.status === "success"
                        ? "bg-green-100 text-green-700"
                        : p.status === "failed"
                        ? "bg-red-100 text-red-700"
                        : "bg-yellow-100 text-yellow-700"
                    }`}
                  >
                    {p.status}
                  </span>
                </td>

                <td className="p-2">
                  {new Date(p.created_at).toLocaleDateString()}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default Dashboard;