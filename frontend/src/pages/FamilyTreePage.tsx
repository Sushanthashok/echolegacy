import React, { useEffect, useState } from 'react'
import { GitFork, Plus, Sparkles, Trash2, Users, Heart, Calendar, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { communityApi, type FamilyTreeNode } from '../api/community'
import { WatercolorBrush } from '../components/WatercolorBrush'
import { useAuthStore } from '../store/authStore'

const GENERATION_LABELS: Record<number, string> = {
  [-3]: 'Great-Grandparents & Elders',
  [-2]: 'Grandparents Generation',
  [-1]: 'Parents, Aunts & Uncles',
  [0]: 'Current Generation',
  [1]: 'Children Generation',
  [2]: 'Grandchildren & Descendants',
  [3]: 'Future Generations',
}

function getGenerationLabel(level: number): string {
  return GENERATION_LABELS[level] || `Generation ${level >= 0 ? `+${level}` : level}`
}

export const FamilyTreePage: React.FC = () => {
  const { families, activeFamilyId } = useAuthStore()
  const activeFamily = families.find((f) => f.id === activeFamilyId) || families[0]

  const [nodes, setNodes] = useState<FamilyTreeNode[]>([])
  const [loading, setLoading] = useState(true)
  const [showAddForm, setShowAddForm] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [importing, setImporting] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const [name, setName] = useState('')
  const [relationshipLabel, setRelationshipLabel] = useState('Family Member')
  const [generationLevel, setGenerationLevel] = useState<number>(0)
  const [birthYear, setBirthYear] = useState('')
  const [spouseName, setSpouseName] = useState('')
  const [parentNodeId, setParentNodeId] = useState('')
  const [bio, setBio] = useState('')

  useEffect(() => {
    if (activeFamily) {
      loadTree(activeFamily.id)
    } else {
      setNodes([])
      setLoading(false)
    }
  }, [activeFamily?.id])

  const loadTree = async (familyId: string) => {
    setLoading(true)
    setError(null)
    try {
      const res = await communityApi.getTree(familyId)
      setNodes(res.data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not load family tree.')
    } finally {
      setLoading(false)
    }
  }

  const handleImport = async () => {
    if (!activeFamily) return
    setImporting(true)
    setError(null)
    setNotice(null)
    try {
      const res = await communityApi.importTreeNodes(activeFamily.id)
      const count = res.data.added_count
      setNotice(
        count > 0
          ? `Added ${count} new relative${count === 1 ? '' : 's'} from active family members and AI story tags.`
          : 'No new relatives found to import (members and story mentions are already in your tree).'
      )
      await loadTree(activeFamily.id)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not import relatives.')
    } finally {
      setImporting(false)
    }
  }

  const handleCreateNode = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!activeFamily || !name.trim()) return
    setSubmitting(true)
    setError(null)
    setNotice(null)
    try {
      const parsedBirthYear = birthYear.trim() ? parseInt(birthYear.trim(), 10) : null
      await communityApi.createTreeNode(activeFamily.id, {
        name: name.trim(),
        relationship_label: relationshipLabel.trim() || 'Relative',
        generation_level: generationLevel,
        birth_year: parsedBirthYear && !Number.isNaN(parsedBirthYear) ? parsedBirthYear : null,
        spouse_name: spouseName.trim() || null,
        parent_node_id: parentNodeId || null,
        bio: bio.trim() || null,
      })
      setName('')
      setRelationshipLabel('Family Member')
      setBirthYear('')
      setSpouseName('')
      setParentNodeId('')
      setBio('')
      setShowAddForm(false)
      await loadTree(activeFamily.id)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not add relative to tree.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDeleteNode = async (nodeId: string) => {
    if (!activeFamily) return
    try {
      await communityApi.deleteTreeNode(activeFamily.id, nodeId)
      setNodes((prev) => prev.filter((n) => n.id !== nodeId))
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Only family admins or moderators can remove tree entries.')
    }
  }

  if (!activeFamily) {
    return (
      <div style={{ maxWidth: 680, width: '100%', margin: 'auto', padding: '48px 20px' }} className="page-enter">
        <div className="glass empty-state" style={{ padding: 48 }}>
          <Users size={48} style={{ opacity: 0.45 }} />
          <div>
            <p style={{ fontSize: '1.1rem', fontWeight: 600, color: 'var(--color-text-primary)' }}>
              Join or Create a Family First
            </p>
            <p style={{ fontSize: '0.9rem', marginTop: 6 }}>
              Map out generations, spouses, and storytellers in your private family tree.
            </p>
          </div>
          <Link to="/families" className="btn btn-primary" style={{ textDecoration: 'none' }}>
            Go to Family Management
          </Link>
        </div>
      </div>
    )
  }

  const canManageNodes = activeFamily.my_role === 'admin' || activeFamily.my_role === 'moderator'
  const treeHeading = activeFamily.name.toLowerCase().includes('family')
    ? `${activeFamily.name} Tree`
    : `${activeFamily.name} Family Tree`

  // Group nodes by generation_level ascending
  const generationLevels = Array.from(new Set(nodes.map((n) => n.generation_level))).sort((a, b) => a - b)
  const nodeById = Object.fromEntries(nodes.map((n) => [n.id, n]))

  return (
    <div style={{ maxWidth: 1080, width: '100%', margin: '0 auto', padding: '44px 24px' }} className="page-enter">
      {/* Header */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          flexWrap: 'wrap',
          gap: 16,
          marginBottom: 24,
        }}
      >
        <div>
          <span className="eyebrow">EchoLegacy · Lineage</span>
          <h1 style={{ fontSize: '2rem', fontWeight: 700, marginBottom: 2, display: 'flex', alignItems: 'center', gap: 10 }}>
            <GitFork size={26} color="var(--color-amber-400)" />
            {treeHeading}
          </h1>
          <WatercolorBrush width={240} />
          <p style={{ color: 'var(--color-text-secondary)', fontSize: '0.92rem' }}>
            Visualize generations, lineage connections, and relatives mentioned across {activeFamily.name} stories.
          </p>
        </div>

        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <button
            className="btn btn-secondary"
            onClick={handleImport}
            disabled={importing}
            title="Auto-import active family members and relatives tagged by AI in stories"
          >
            <Sparkles size={16} color="var(--color-amber-400)" />
            {importing ? 'Importing...' : 'Auto-Import Members & Stories'}
          </button>

          <button
            className="btn btn-primary"
            onClick={() => setShowAddForm((prev) => !prev)}
          >
            {showAddForm ? <X size={16} /> : <Plus size={16} />}
            {showAddForm ? 'Close Form' : 'Add Relative'}
          </button>
        </div>
      </div>

      {notice && (
        <div
          style={{
            marginBottom: 18,
            padding: '10px 14px',
            borderRadius: 10,
            background: '#e6f4ec',
            border: '1px solid #b8e0ca',
            color: '#1f6a44',
            fontSize: '0.88rem',
          }}
        >
          {notice}
        </div>
      )}

      {error && (
        <div
          style={{
            marginBottom: 18,
            padding: '10px 14px',
            borderRadius: 10,
            background: 'rgba(201, 59, 59, 0.08)',
            border: '1px solid rgba(201, 59, 59, 0.3)',
            color: '#b92b2b',
            fontSize: '0.88rem',
          }}
        >
          {error}
        </div>
      )}

      {/* Add Relative Form */}
      {showAddForm && (
        <form
          onSubmit={handleCreateNode}
          className="glass"
          style={{ padding: 22, marginBottom: 26, border: '1px solid rgba(77, 100, 61, 0.28)' }}
        >
          <h3 style={{ fontSize: '1.05rem', marginBottom: 14, color: 'var(--color-amber-400)' }}>
            Add Relative to Tree
          </h3>
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
              gap: 12,
              marginBottom: 12,
            }}
          >
            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                Full Name *
              </label>
              <input
                type="text"
                className="input"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
                placeholder="e.g. Meenakshi Nair"
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                Relationship Label
              </label>
              <input
                type="text"
                className="input"
                value={relationshipLabel}
                onChange={(e) => setRelationshipLabel(e.target.value)}
                placeholder="e.g. Grandmother, Uncle, Cousin"
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                Generation Tier
              </label>
              <select
                className="input"
                value={generationLevel}
                onChange={(e) => setGenerationLevel(Number(e.target.value))}
              >
                <option value={-2}>-2 · Grandparents & Elders</option>
                <option value={-1}>-1 · Parents, Aunts & Uncles</option>
                <option value={0}>0 · Current Generation</option>
                <option value={1}>+1 · Children</option>
                <option value={2}>+2 · Grandchildren</option>
              </select>
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                Birth Year (optional)
              </label>
              <input
                type="number"
                className="input"
                value={birthYear}
                onChange={(e) => setBirthYear(e.target.value)}
                min={1800}
                max={2100}
                placeholder="e.g. 1948"
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                Spouse / Partner (optional)
              </label>
              <input
                type="text"
                className="input"
                value={spouseName}
                onChange={(e) => setSpouseName(e.target.value)}
                placeholder="e.g. Krishnan"
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                Parent Node (optional)
              </label>
              <select
                className="input"
                value={parentNodeId}
                onChange={(e) => setParentNodeId(e.target.value)}
              >
                <option value="">None specified</option>
                {nodes.map((n) => (
                  <option key={n.id} value={n.id}>
                    {n.name} ({n.relationship_label})
                  </option>
                ))}
              </select>
            </div>

            <div style={{ gridColumn: '1 / -1' }}>
              <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                Short Bio / Notes
              </label>
              <textarea
                className="input"
                rows={2}
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="Known for homemade mango pickles, lived in Palakkad..."
              />
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button type="button" className="btn btn-secondary" onClick={() => setShowAddForm(false)}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Adding...' : 'Add to Tree'}
            </button>
          </div>
        </form>
      )}

      {/* Generation Tiers */}
      {loading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          {[1, 2].map((i) => (
            <div key={i} className="glass skeleton" style={{ height: 150, borderRadius: 16 }} />
          ))}
        </div>
      ) : nodes.length === 0 ? (
        <div className="glass empty-state" style={{ padding: 48 }}>
          <GitFork size={46} style={{ opacity: 0.45 }} />
          <div>
            <p style={{ fontSize: '1.08rem', fontWeight: 600, color: 'var(--color-text-primary)' }}>
              Your family tree has no entries yet
            </p>
            <p style={{ fontSize: '0.88rem', marginTop: 6 }}>
              Click &ldquo;Auto-Import Members &amp; Stories&rdquo; to populate relatives automatically, or add someone manually.
            </p>
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {generationLevels.map((level, tierIdx) => {
            const tierNodes = nodes.filter((n) => n.generation_level === level)
            return (
              <React.Fragment key={level}>
                {tierIdx > 0 && (
                  <div style={{ display: 'flex', justifyContent: 'center', margin: '-4px 0' }}>
                    <div
                      style={{
                        width: 2,
                        height: 26,
                        background: 'rgba(77, 100, 61, 0.32)',
                      }}
                    />
                  </div>
                )}

                <div className="glass" style={{ padding: 20 }}>
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      marginBottom: 16,
                      paddingBottom: 10,
                      borderBottom: '1px solid var(--color-border)',
                    }}
                  >
                    <span
                      style={{
                        fontSize: '0.85rem',
                        fontWeight: 700,
                        textTransform: 'uppercase',
                        letterSpacing: '0.06em',
                        color: 'var(--color-amber-400)',
                      }}
                    >
                      {getGenerationLabel(level)}
                    </span>
                    <span style={{ fontSize: '0.78rem', color: 'var(--color-text-muted)' }}>
                      {tierNodes.length} {tierNodes.length === 1 ? 'person' : 'people'}
                    </span>
                  </div>

                  <div
                    style={{
                      display: 'grid',
                      gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 240px), 1fr))',
                      gap: 14,
                    }}
                  >
                    {tierNodes.map((node) => {
                      const parent = node.parent_node_id ? nodeById[node.parent_node_id] : null
                      return (
                        <div
                          key={node.id}
                          style={{
                            padding: 16,
                            borderRadius: 12,
                            background: 'var(--color-surface-2)',
                            border: '1px solid var(--color-border)',
                            display: 'flex',
                            flexDirection: 'column',
                            gap: 8,
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
                            <div>
                              <h3 style={{ fontSize: '1.05rem', fontWeight: 600, color: 'var(--color-text-primary)' }}>
                                {node.name}
                              </h3>
                              <span
                                style={{
                                  display: 'inline-block',
                                  marginTop: 4,
                                  fontSize: '0.75rem',
                                  padding: '2px 8px',
                                  borderRadius: 999,
                                  background: 'var(--color-amber-100)',
                                  color: 'var(--color-amber-600)',
                                  fontWeight: 500,
                                }}
                              >
                                {node.relationship_label}
                              </span>
                            </div>

                            {canManageNodes && (
                              <button
                                className="btn btn-ghost"
                                onClick={() => handleDeleteNode(node.id)}
                                title="Remove relative from tree"
                                style={{ padding: '4px 6px', color: '#b92b2b' }}
                              >
                                <Trash2 size={14} />
                              </button>
                            )}
                          </div>

                          <div style={{ display: 'flex', flexDirection: 'column', gap: 4, fontSize: '0.82rem', color: 'var(--color-text-secondary)' }}>
                            {node.birth_year && (
                              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                                <Calendar size={13} /> Born {node.birth_year}
                              </span>
                            )}
                            {node.spouse_name && (
                              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                                <Heart size={13} color="#b4536e" /> Spouse: {node.spouse_name}
                              </span>
                            )}
                            {parent && (
                              <span style={{ fontSize: '0.78rem', color: 'var(--color-amber-500)', fontWeight: 500 }}>
                                Child of {parent.name}
                              </span>
                            )}
                          </div>

                          {node.bio && (
                            <p style={{ fontSize: '0.84rem', color: 'var(--color-text-secondary)', lineHeight: 1.45, marginTop: 2 }}>
                              {node.bio}
                            </p>
                          )}
                        </div>
                      )
                    })}
                  </div>
                </div>
              </React.Fragment>
            )
          })}
        </div>
      )}
    </div>
  )
}
