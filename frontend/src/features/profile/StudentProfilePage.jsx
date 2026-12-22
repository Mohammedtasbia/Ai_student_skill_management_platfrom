import React, { useEffect, useState } from "react";
import { Plus, Save, Trash2 } from "lucide-react";
import { api } from "../../services/api";

const FALLBACK_ROLES = [
  "Data Scientist",
  "AI/ML Engineer",
  "Full-Stack AI Developer",
  "Cloud & MLOps Engineer",
  "Backend Software Engineer",
  "Frontend React Developer",
  "Data Engineer",
  "Generative AI & LLM Engineer",
  "DevOps & Cloud Architect",
  "Product & Technical Analyst",
];

export default function StudentProfilePage() {
  const [profile, setProfile] = useState(null);
  const [careerRoles, setCareerRoles] = useState(FALLBACK_ROLES);
  const [certInput, setCertInput] = useState("");
  const [interestInput, setInterestInput] = useState("");
  const [projTitle, setProjTitle] = useState("");
  const [projDesc, setProjDesc] = useState("");
  const [savedMsg, setSavedMsg] = useState("");

  useEffect(() => {
    api.getProfile().then(setProfile);
    api
      .getCareerRolesCatalog()
      .then((list) => {
        if (Array.isArray(list) && list.length) {
          setCareerRoles(list.map((r) => r.title));
        }
      })
      .catch(() => {});
  }, []);

  if (!profile) {
    return <div className="py-12 text-center text-slate-500">Loading profile...</div>;
  }

  const handleSave = async (e) => {
    e.preventDefault();
    const updated = await api.updateProfile({
      full_name: profile.user.full_name,
      phone: profile.phone,
      location: profile.location,
      university: profile.university,
      degree: profile.degree,
      semester: profile.semester,
      cgpa: Number(profile.cgpa),
      bio: profile.bio,
      certifications: profile.certifications,
      projects: profile.projects,
      interests: profile.interests,
      target_career_role: profile.target_career_role,
    });
    setProfile(updated);
    setSavedMsg(`Profile saved! Completion is now ${updated.completion_percentage}%.`);
  };

  const addCert = () => {
    if (!certInput.trim()) return;
    setProfile({ ...profile, certifications: [...profile.certifications, certInput.trim()] });
    setCertInput("");
  };

  const addInterest = () => {
    if (!interestInput.trim()) return;
    setProfile({ ...profile, interests: [...profile.interests, interestInput.trim()] });
    setInterestInput("");
  };

  const addProject = () => {
    if (!projTitle.trim()) return;
    setProfile({
      ...profile,
      projects: [...profile.projects, { title: projTitle.trim(), description: projDesc.trim(), tech_stack: [] }],
    });
    setProjTitle("");
    setProjDesc("");
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-blue-600 to-sky-500 text-white text-xl font-bold grid place-items-center">
            {profile.user.full_name[0]}
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">{profile.user.full_name}</h1>
            <p className="text-sm text-slate-500">{profile.degree} • {profile.university || "Add University"}</p>
          </div>
        </div>
        <div className="w-full sm:w-64">
          <div className="flex justify-between text-xs font-semibold mb-1">
            <span>Profile Completion</span>
            <span className="text-blue-600">{profile.completion_percentage}%</span>
          </div>
          <div className="h-2.5 bg-slate-100 rounded-full overflow-hidden">
            <div className="h-full bg-blue-600 rounded-full" style={{ width: `${profile.completion_percentage}%` }} />
          </div>
        </div>
      </div>

      {savedMsg && <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 px-4 py-3 rounded-xl text-sm">{savedMsg}</div>}

      <form onSubmit={handleSave} className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <h2 className="font-bold text-slate-900">Personal &amp; Academic Details</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="text-xs font-semibold text-slate-600 space-y-1">
              <span>Full Name</span>
              <input className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" value={profile.user.full_name} onChange={(e) => setProfile({ ...profile, user: { ...profile.user, full_name: e.target.value } })} />
            </label>
            <label className="text-xs font-semibold text-slate-600 space-y-1">
              <span>Phone</span>
              <input className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" value={profile.phone} onChange={(e) => setProfile({ ...profile, phone: e.target.value })} />
            </label>
            <label className="text-xs font-semibold text-slate-600 space-y-1">
              <span>Location</span>
              <input className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" value={profile.location} onChange={(e) => setProfile({ ...profile, location: e.target.value })} />
            </label>
            <label className="text-xs font-semibold text-slate-600 space-y-1">
              <span>University</span>
              <input className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" value={profile.university} onChange={(e) => setProfile({ ...profile, university: e.target.value })} />
            </label>
            <label className="text-xs font-semibold text-slate-600 space-y-1">
              <span>Degree</span>
              <input className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" value={profile.degree} onChange={(e) => setProfile({ ...profile, degree: e.target.value })} />
            </label>
            <label className="text-xs font-semibold text-slate-600 space-y-1">
              <span>Semester</span>
              <input className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" value={profile.semester} onChange={(e) => setProfile({ ...profile, semester: e.target.value })} />
            </label>
            <label className="text-xs font-semibold text-slate-600 space-y-1">
              <span>CGPA</span>
              <input type="number" step="0.01" min="0" max="10" className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" value={profile.cgpa} onChange={(e) => setProfile({ ...profile, cgpa: e.target.value })} />
            </label>
            <label className="text-xs font-semibold text-slate-600 space-y-1">
              <span>Target Career Role</span>
              <select className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm bg-white" value={profile.target_career_role} onChange={(e) => setProfile({ ...profile, target_career_role: e.target.value })}>
                {careerRoles.map((roleTitle) => (
                  <option key={roleTitle} value={roleTitle}>{roleTitle}</option>
                ))}
              </select>
            </label>
          </div>

          <label className="block text-xs font-semibold text-slate-600 space-y-1">
            <span>Bio</span>
            <textarea rows={3} className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" value={profile.bio} onChange={(e) => setProfile({ ...profile, bio: e.target.value })} />
          </label>

          <button type="submit" className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold px-5 py-2.5 rounded-xl text-sm">
            <Save className="w-4 h-4" /> Save Profile
          </button>
        </div>

        <div className="space-y-6">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
            <h2 className="font-bold text-slate-900">Certifications</h2>
            <div className="flex gap-2">
              <input className="flex-1 border border-slate-300 rounded-xl px-3 py-2 text-sm" placeholder="Add certification..." value={certInput} onChange={(e) => setCertInput(e.target.value)} />
              <button type="button" onClick={addCert} className="px-3 py-2 rounded-xl bg-slate-900 text-white text-sm font-semibold"><Plus className="w-4 h-4" /></button>
            </div>
            <div className="flex flex-wrap gap-2">
              {profile.certifications.map((c, idx) => (
                <span key={idx} className="inline-flex items-center gap-1.5 bg-blue-50 text-blue-700 text-xs font-semibold px-3 py-1.5 rounded-full">
                  {c}
                  <button type="button" onClick={() => setProfile({ ...profile, certifications: profile.certifications.filter((_, i) => i !== idx) })}>×</button>
                </span>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
            <h2 className="font-bold text-slate-900">Interests</h2>
            <div className="flex gap-2">
              <input className="flex-1 border border-slate-300 rounded-xl px-3 py-2 text-sm" placeholder="e.g. GenAI, Cloud, React..." value={interestInput} onChange={(e) => setInterestInput(e.target.value)} />
              <button type="button" onClick={addInterest} className="px-3 py-2 rounded-xl bg-slate-900 text-white text-sm font-semibold"><Plus className="w-4 h-4" /></button>
            </div>
            <div className="flex flex-wrap gap-2">
              {profile.interests.map((tag, idx) => (
                <span key={idx} className="inline-flex items-center gap-1.5 bg-violet-50 text-violet-700 text-xs font-semibold px-3 py-1.5 rounded-full">
                  {tag}
                  <button type="button" onClick={() => setProfile({ ...profile, interests: profile.interests.filter((_, i) => i !== idx) })}>×</button>
                </span>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
            <h2 className="font-bold text-slate-900">Projects</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <input className="border border-slate-300 rounded-xl px-3 py-2 text-sm" placeholder="Project title" value={projTitle} onChange={(e) => setProjTitle(e.target.value)} />
              <div className="flex gap-2">
                <input className="flex-1 border border-slate-300 rounded-xl px-3 py-2 text-sm" placeholder="Short summary" value={projDesc} onChange={(e) => setProjDesc(e.target.value)} />
                <button type="button" onClick={addProject} className="px-3 py-2 rounded-xl bg-slate-900 text-white text-sm font-semibold"><Plus className="w-4 h-4" /></button>
              </div>
            </div>
            <div className="space-y-2">
              {profile.projects.map((p, idx) => (
                <div key={idx} className="flex items-center justify-between p-3 rounded-xl bg-slate-50 border border-slate-100">
                  <div>
                    <div className="text-sm font-semibold">{p.title}</div>
                    <div className="text-xs text-slate-500">{p.description}</div>
                  </div>
                  <button type="button" onClick={() => setProfile({ ...profile, projects: profile.projects.filter((_, i) => i !== idx) })} className="text-rose-500 p-1">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      </form>
    </div>
  );
}
