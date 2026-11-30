"use client";

import React, { useState, useEffect } from "react";
import { Shield, ShieldAlert, UserCheck, Search, CheckCircle, Clock } from "lucide-react";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";

export function UserManagementView({ currentUser }: { currentUser: any }) {
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchUsers();
  }, []);

  const fetchUsers = async () => {
    try {
      setLoading(true);
      const data = await api.listUsers();
      setUsers(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleRoleChange = async (userId: string, newRole: string) => {
    try {
      await api.updateUserRole(userId, newRole);
      fetchUsers();
    } catch (err: any) {
      alert(err.message || "Failed to update role");
    }
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Title */}
      <div>
        <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
          User & Access Control Management
          <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
            Role-Based Access Control (RBAC)
          </span>
        </h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Manage institutional roles, permissions, and audit logs. Super Admin bootstrap protected.
        </p>
      </div>

      {/* Users Table */}
      <div className="rounded-xl bg-[#0D1322] border border-[#1E293B] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#121A2D] text-slate-400 border-b border-[#1E293B]">
              <tr>
                <th className="px-5 py-3 font-medium">User</th>
                <th className="px-5 py-3 font-medium">Company / Organization</th>
                <th className="px-5 py-3 font-medium">Auth Provider</th>
                <th className="px-5 py-3 font-medium">Role Permission</th>
                <th className="px-5 py-3 font-medium">Status</th>
                <th className="px-5 py-3 font-medium text-center">Modify Role</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E293B]">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-[#121A2D] transition">
                  <td className="px-5 py-3">
                    <div className="flex items-center space-x-2.5">
                      <div className="w-8 h-8 rounded-full bg-indigo-900/60 border border-indigo-500/30 flex items-center justify-center font-bold text-indigo-300">
                        {u.full_name?.charAt(0) || "U"}
                      </div>
                      <div>
                        <p className="font-bold text-white text-xs">{u.full_name}</p>
                        <p className="text-[11px] text-slate-400 font-mono">{u.email}</p>
                      </div>
                    </div>
                  </td>

                  <td className="px-5 py-3 text-slate-300 font-medium">
                    {u.company_name || "SLBM Institutional"}
                  </td>

                  <td className="px-5 py-3">
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-[#1E293B] text-[10px] uppercase font-mono font-bold">
                      {u.auth_provider}
                    </span>
                  </td>

                  <td className="px-5 py-3 font-mono font-bold">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] uppercase font-bold ${
                        u.role === "super_admin"
                          ? "bg-rose-500/10 text-rose-400 border border-rose-500/20"
                          : u.role === "admin"
                          ? "bg-indigo-500/10 text-indigo-400 border border-indigo-500/20"
                          : u.role === "analyst"
                          ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                          : "bg-slate-700/30 text-slate-400"
                      }`}
                    >
                      {u.role.replace("_", " ")}
                    </span>
                  </td>

                  <td className="px-5 py-3">
                    <span className="flex items-center space-x-1 text-emerald-400 text-xs">
                      <CheckCircle className="w-3.5 h-3.5" />
                      <span>Active</span>
                    </span>
                  </td>

                  <td className="px-5 py-3 text-center">
                    {currentUser?.role === "super_admin" ? (
                      <select
                        value={u.role}
                        onChange={(e) => handleRoleChange(u.id, e.target.value)}
                        className="bg-[#080C16] border border-[#1E293B] rounded px-2 py-1 text-xs text-white focus:outline-none cursor-pointer"
                      >
                        <option value="super_admin">Super Admin</option>
                        <option value="admin">Admin</option>
                        <option value="analyst">Analyst</option>
                        <option value="read_only">Read-only User</option>
                      </select>
                    ) : (
                      <span className="text-slate-500 text-[11px]">Protected</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
