import React, { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { api } from "../services/api";
import { Icons } from "./Icons";
import { statusToClass, localizedValue } from "../utils/status";

interface FactoryMapProps {
  onSelectMachine: (code: string) => void;
  triggerRefresh: boolean;
}

export default function FactoryMap({ onSelectMachine, triggerRefresh }: FactoryMapProps) {
  const { t } = useTranslation();
  const [machines, setMachines] = useState<any[]>([]);
  const [selectedNode, setSelectedNode] = useState<any>(null);
  const [telemetry, setTelemetry] = useState<any>(null);

  useEffect(() => {
    let ws: WebSocket | null = null;
    try {
      ws = api.getTelemetryWebSocket();
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.telemetry) {
          setTelemetry(data.telemetry);
        }
      };
    } catch (e) {
      console.warn("WS error in map", e);
    }
    return () => {
      if (ws) ws.close();
    };
  }, []);

  const renderTelemetryInfo = (eqId: string) => {
    if (!telemetry) return null;
    
    let content = null;
    if (eqId === "EQ-001") {
      content = (
        <>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span style={{ color: 'var(--text-secondary)' }}>{t("factoryMap.telemetry.temperature")}</span>
            <span style={{ fontWeight: 600, color: telemetry.EQ001_temp > 95.0 ? 'var(--status-down)' : 'inherit' }}>{telemetry.EQ001_temp} °C</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span style={{ color: 'var(--text-secondary)' }}>{t("factoryMap.telemetry.pressure")}</span>
            <span>{telemetry.EQ001_press} bar</span>
          </div>
        </>
      );
    } else if (eqId === "EQ-002") {
      content = (
        <>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span style={{ color: 'var(--text-secondary)' }}>{t("factoryMap.telemetry.vibration")}</span>
            <span style={{ fontWeight: 600, color: telemetry.EQ002_vib > 6.0 ? 'var(--status-down)' : 'inherit' }}>{telemetry.EQ002_vib} mm/s</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span style={{ color: 'var(--text-secondary)' }}>{t("factoryMap.telemetry.speed")}</span>
            <span>{telemetry.EQ002_rpm} RPM</span>
          </div>
        </>
      );
    } else if (eqId === "EQ-003") {
      content = (
        <>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span style={{ color: 'var(--text-secondary)' }}>{t("factoryMap.telemetry.voltage")}</span>
            <span style={{ fontWeight: 600, color: telemetry.EQ003_volt < 5.0 ? 'var(--status-down)' : 'inherit' }}>{telemetry.EQ003_volt} Vcc</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span style={{ color: 'var(--text-secondary)' }}>{t("factoryMap.telemetry.current")}</span>
            <span>{telemetry.EQ003_curr} A</span>
          </div>
        </>
      );
    } else if (eqId === "EQ-004") {
      content = (
        <>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span style={{ color: 'var(--text-secondary)' }}>{t("factoryMap.telemetry.oilLevel")}</span>
            <span style={{ fontWeight: 600, color: telemetry.EQ004_oil < 20.0 ? 'var(--status-down)' : 'inherit' }}>{telemetry.EQ004_oil} %</span>
          </div>
        </>
      );
    }

    if (!content) return null;

    return (
      <div style={{ 
        marginTop: '12px', 
        padding: '8px 12px', 
        borderRadius: '8px', 
        background: 'rgba(34, 211, 238, 0.06)', 
        border: '1px solid rgba(34, 211, 238, 0.15)',
        fontSize: '0.75rem',
        display: 'flex',
        flexDirection: 'column',
        gap: '6px'
      }}>
        <div style={{ fontWeight: 700, color: 'var(--primary-light)', fontSize: '0.7rem', textTransform: 'uppercase', letterSpacing: '0.05em', borderBottom: '1px solid rgba(34, 211, 238, 0.15)', paddingBottom: '4px', marginBottom: '2px' }}>
          {t("factoryMap.telemetry.title")}
        </div>
        {content}
      </div>
    );
  };
  
  // Tabs: "info" (legend/selected node) or "config" (place/remove machines)
  const [activeTab, setActiveTab] = useState<"info" | "config">("info");
  
  // Placement/Positioning mode states
  const [placingEquipment, setPlacingEquipment] = useState<any | null>(null);
  const [searchQuery, setSearchQuery] = useState("");

  // Persisted positions state (initializes with defaults, updates to localStorage)
  const [positions, setPositions] = useState<{ [key: string]: { x: number, y: number } }>(() => {
    const saved = localStorage.getItem("gmao_equipment_positions");
    if (saved) {
      try {
        return JSON.parse(saved);
      } catch (e) {
        console.error("Error parsing saved equipment positions", e);
      }
    }
    return {
      "EQ-001": { x: 730, y: 150 }, // Centrale Énergétique
      "EQ-002": { x: 230, y: 140 }, // Atelier Assemblage (Pompe KSB)
      "EQ-003": { x: 480, y: 320 }, // Atelier Emballage (Robot ABB)
      "EQ-004": { x: 180, y: 310 }  // Atelier Assemblage (Convoyeur)
    };
  });

  useEffect(() => {
    async function loadMachines() {
      try {
        const data = await api.getEquipments();
        setMachines(data);
      } catch (err) {
        console.error("Error loading machines on map", err);
      }
    }
    loadMachines();
  }, [triggerRefresh]);

  const handleNodeClick = (node: any) => {
    setSelectedNode(node);
  };

  const getStatusColorClass = (status: string) => {
    switch (status) {
      case "En marche": return "green";
      case "En maintenance": return "orange";
      case "En panne": return "red";
      default: return "grey";
    }
  };

  const saveMachinePosition = (equipmentId: string, x: number, y: number) => {
    const updated = { ...positions, [equipmentId]: { x, y } };
    setPositions(updated);
    localStorage.setItem("gmao_equipment_positions", JSON.stringify(updated));
  };

  const removeMachinePosition = (equipmentId: string) => {
    const updated = { ...positions };
    delete updated[equipmentId];
    setPositions(updated);
    localStorage.setItem("gmao_equipment_positions", JSON.stringify(updated));
    if (selectedNode?.equipment_id === equipmentId) {
      setSelectedNode(null);
    }
  };

  // Interactive 3D floor click positioning handler
  const handleFloorClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!placingEquipment) return;

    const target = e.target as HTMLElement;
    const floorEl = e.currentTarget;
    
    let x = e.nativeEvent.offsetX;
    let y = e.nativeEvent.offsetY;
    
    // Accumulate offsets relative to the rotated floor element
    let current = target;
    while (current && current !== floorEl) {
      x += current.offsetLeft || 0;
      y += current.offsetTop || 0;
      current = current.parentElement as HTMLElement;
    }
    
    // Clamp to bounds
    x = Math.max(15, Math.min(885, x));
    y = Math.max(15, Math.min(485, y));

    saveMachinePosition(placingEquipment.equipment_id, x, y);
    setPlacingEquipment(null);
  };

  const filteredMachines = machines.filter(m => 
    m.equipment_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
    m.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="factory-map-card">
      {/* Banner when positioning mode is active */}
      {placingEquipment && (
        <div style={{
          background: 'rgba(34, 211, 238, 0.12)',
          border: '1px solid var(--primary-light)',
          padding: '12px 18px',
          borderRadius: '12px',
          marginBottom: '16px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          boxShadow: 'var(--shadow-glow)'
        }}>
          <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--primary-light)', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <strong>{t("factoryMap.placementMode.active")}</strong> {t("factoryMap.placementMode.clickToPlace", { name: placingEquipment.name, id: placingEquipment.equipment_id })}
          </span>
          <button
            className="btn btn-secondary"
            style={{ padding: '4px 10px', fontSize: '0.75rem', borderColor: 'var(--primary-light)', color: 'var(--primary-light)' }}
            onClick={() => setPlacingEquipment(null)}
          >
            {t("factoryMap.placementMode.cancel")}
          </button>
        </div>
      )}

      <div className="chart-header" style={{ marginBottom: '16px' }}>
        <div>
          <span className="chart-title">{t("factoryMap.header.title")}</span>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
            {t("factoryMap.header.subtitle")}
          </p>
        </div>
      </div>

      <div className="map-grid-layout">
        {/* 3D Map Blueprint */}
        <div className="factory-map-container">
          <div 
            className="factory-3d-floor" 
            onClick={handleFloorClick}
            style={{ cursor: placingEquipment ? 'crosshair' : 'default' }}
          >
            
            {/* Zone 1: Atelier Assemblage */}
            <div className="zone-rect zone-assemblage">
              <span className="zone-label">{t("factoryMap.zones.assembly")}</span>
            </div>

            {/* Zone 2: Atelier Emballage */}
            <div className="zone-rect zone-emballage">
              <span className="zone-label">{t("factoryMap.zones.packaging")}</span>
            </div>

            {/* Zone 3: Centrale Énergétique */}
            <div className="zone-rect zone-energetique">
              <span className="zone-label">{t("factoryMap.zones.powerPlant")}</span>
            </div>

            {/* Pathways / Roads */}
            <div className="pathway-line central-corridor">
              <span className="pathway-label">{t("factoryMap.zones.centralCorridor")}</span>
            </div>
            <div className="pathway-line central-corridor-vert"></div>

            {/* Render Nodes */}
            {machines.map((machine) => {
              const pos = positions[machine.equipment_id];
              if (!pos) return null; // Only render placed machines
              
              const isSelected = selectedNode?.id === machine.id;
              const statusColor = getStatusColorClass(machine.status);
              
              return (
                <div 
                  key={machine.id} 
                  className="map-3d-node"
                  style={{ left: `${pos.x}px`, top: `${pos.y}px` }}
                  onClick={(e) => {
                    if (placingEquipment) return; // Let floor click handler place
                    e.stopPropagation();
                    handleNodeClick(machine);
                  }}
                >
                  {/* Shadow on the floor */}
                  <div className="node-shadow-3d"></div>

                  {/* Standing stem */}
                  <div className="node-stem-3d"></div>

                  {/* Upright billboard card */}
                  <div className={`node-card-3d ${isSelected ? 'selected' : ''} glow-${statusColor}`}>
                    <span className={`node-card-dot ${statusColor}`} />
                    <span className="node-card-text">
                      {machine.equipment_id} : {machine.name.split(' ')[0]}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Legend / Configuration Panel */}
        <div className="map-legend">
          {/* Tab Selection */}
          <div className="btn-group" style={{ width: '100%', marginBottom: '16px' }}>
            <button 
              className={`btn-group-item ${activeTab === 'info' ? 'active' : ''}`} 
              style={{ flex: 1, textAlign: 'center' }}
              onClick={() => setActiveTab("info")}
            >
              {t("factoryMap.tabs.info")}
            </button>
            <button
              className={`btn-group-item ${activeTab === 'config' ? 'active' : ''}`}
              style={{ flex: 1, textAlign: 'center' }}
              onClick={() => setActiveTab("config")}
            >
              {t("factoryMap.tabs.place")}
            </button>
          </div>

          {activeTab === "info" ? (
            selectedNode ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--primary-light)' }}>{selectedNode.equipment_id}</span>
                  <span className={`eq-status-badge status-badge-${statusToClass(selectedNode.status)}`}>
                    {localizedValue(t, selectedNode.status)}
                  </span>
                </div>
                <h4 style={{ fontFamily: 'var(--font-display)', fontSize: '1.05rem', fontWeight: 600 }}>{selectedNode.name}</h4>
                
                <div style={{ fontSize: '0.8rem', display: 'flex', flexDirection: 'column', gap: '8px', borderTop: '1px solid var(--border-color)', paddingTop: '12px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: 'var(--text-secondary)' }}>{t("factoryMap.inspector.manufacturer")}</span>
                    <span>{selectedNode.manufacturer}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: 'var(--text-secondary)' }}>{t("factoryMap.inspector.location")}</span>
                    <span>{selectedNode.location?.name || t("factoryMap.inspector.zoneFallback")}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: 'var(--text-secondary)' }}>{t("factoryMap.inspector.productionLine")}</span>
                    <span>{selectedNode.production_line}</span>
                  </div>
                </div>

                {renderTelemetryInfo(selectedNode.equipment_id)}

                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginTop: '10px' }}>
                  <button className="btn btn-primary" style={{ width: '100%', padding: '6px 12px', fontSize: '0.8rem' }} onClick={() => onSelectMachine(selectedNode.equipment_id)}>
                    {t("factoryMap.inspector.openSheet")}
                  </button>
                  {selectedNode.status === "En panne" && (
                    <div style={{ fontSize: '0.75rem', color: 'var(--status-down)', display: 'flex', gap: '6px', alignItems: 'center', marginTop: '4px', background: 'rgba(239, 68, 68, 0.1)', padding: '6px', borderRadius: '4px' }}>
                      <Icons.Warning size={14} /> {t("factoryMap.inspector.productionStopped")}
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                <span className="role-sim-label" style={{ borderBottom: '1px solid var(--border-color)', paddingBottom: '8px' }}>{t("factoryMap.legend.title")}</span>
                <div className="legend-item">
                  <span className="legend-dot green" />
                  <span>{t("factoryMap.legend.running")}</span>
                </div>
                <div className="legend-item">
                  <span className="legend-dot orange" />
                  <span>{t("factoryMap.legend.maintenance")}</span>
                </div>
                <div className="legend-item">
                  <span className="legend-dot red" />
                  <span>{t("factoryMap.legend.down")}</span>
                </div>
                <div className="legend-item">
                  <span className="legend-dot grey" />
                  <span>{t("factoryMap.legend.outOfService")}</span>
                </div>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', fontStyle: 'italic', borderTop: '1px solid var(--border-color)', paddingTop: '12px', marginTop: '12px' }}>
                  {t("factoryMap.legend.hint")}
                </p>
              </div>
            )
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <span className="role-sim-label" style={{ borderBottom: '1px solid var(--border-color)', paddingBottom: '8px' }}>
                {t("factoryMap.placement.title")}
              </span>

              <input
                type="text"
                placeholder={t("factoryMap.placement.searchPlaceholder")}
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="form-input-custom"
                style={{ fontSize: '0.8rem', padding: '6px 10px', marginBottom: '8px' }}
              />

              <div style={{ maxHeight: '280px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '8px', paddingRight: '4px' }}>
                {filteredMachines.length > 0 ? (
                  filteredMachines.map((machine) => {
                    const isPlaced = !!positions[machine.equipment_id];
                    const statusColor = getStatusColorClass(machine.status);
                    
                    return (
                      <div 
                        key={machine.id} 
                        style={{ 
                          display: 'flex', 
                          alignItems: 'center', 
                          justifyContent: 'space-between', 
                          padding: '8px', 
                          borderRadius: '6px', 
                          background: 'rgba(30, 41, 59, 0.15)',
                          border: '1px solid var(--border-color)'
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', minWidth: 0 }}>
                          <span className={`legend-dot ${statusColor}`} style={{ width: '8px', height: '8px', flexShrink: 0 }} />
                          <span style={{ fontSize: '0.75rem', fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={machine.name}>
                            {machine.equipment_id}
                          </span>
                        </div>
                        
                        <div style={{ display: 'flex', gap: '4px' }}>
                          {isPlaced ? (
                            <>
                              <button 
                                className="btn btn-secondary" 
                                style={{ padding: '3px 6px', fontSize: '0.65rem' }} 
                                onClick={() => {
                                  setPlacingEquipment(machine);
                                  setActiveTab("info");
                                }}
                              >
                                {t("factoryMap.placement.move")}
                              </button>
                              <button
                                className="btn btn-secondary"
                                style={{ padding: '3px 6px', fontSize: '0.65rem', color: 'var(--status-down)' }}
                                onClick={() => removeMachinePosition(machine.equipment_id)}
                              >
                                {t("factoryMap.placement.remove")}
                              </button>
                            </>
                          ) : (
                            <button
                              className="btn btn-primary"
                              style={{ padding: '3px 8px', fontSize: '0.65rem' }}
                              onClick={() => {
                                setPlacingEquipment(machine);
                                setActiveTab("info");
                              }}
                            >
                              {t("factoryMap.placement.place")}
                            </button>
                          )}
                        </div>
                      </div>
                    );
                  })
                ) : (
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', textAlign: 'center', padding: '12px' }}>
                    {t("factoryMap.placement.noMachinesFound")}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
