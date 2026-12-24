import React, { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { api } from "../services/api";

interface IoTSimulatorProps {
  onRefreshTrigger: () => void;
}

export default function IoTSimulator({ onRefreshTrigger }: IoTSimulatorProps) {
  const { t } = useTranslation();
  // Sensor states that fluctuate
  const [telemetry, setTelemetry] = useState({
    EQ001_temp: 68.4,
    EQ001_press: 7.2,
    EQ002_vib: 1.8,
    EQ002_rpm: 1450,
    EQ003_curr: 12.4,
    EQ003_volt: 24.1,
    EQ004_oil: 82
  });

  const [sensorStatus, setSensorStatus] = useState({
    EQ001_temp: "OK",
    EQ002_vib: "OK",
    EQ003_volt: "OK",
    EQ004_oil: "OK"
  });

  // Telemetry simulation or websocket connection
  useEffect(() => {
    let ws: WebSocket | null = null;
    let fallbackInterval: any = null;

    function startLocalSimulation() {
      if (fallbackInterval) return;
      fallbackInterval = setInterval(() => {
        setTelemetry((prev) => {
          const eq001TempOffset = sensorStatus.EQ001_temp === "OK" ? (Math.random() - 0.5) * 0.4 : 0;
          const eq002VibOffset = sensorStatus.EQ002_vib === "OK" ? (Math.random() - 0.5) * 0.1 : 0;
          const eq003CurrOffset = (Math.random() - 0.5) * 0.2;
          const eq004OilOffset = sensorStatus.EQ004_oil === "OK" ? (Math.random() > 0.95 ? -1 : 0) : 0;

          return {
            ...prev,
            EQ001_temp: Number((prev.EQ001_temp + eq001TempOffset).toFixed(1)),
            EQ001_press: Number((7.2 + (Math.random() - 0.5) * 0.15).toFixed(2)),
            EQ002_vib: Number((prev.EQ002_vib + eq002VibOffset).toFixed(2)),
            EQ002_rpm: 1450 + Math.floor((Math.random() - 0.5) * 10),
            EQ003_curr: Number((prev.EQ003_curr + eq003CurrOffset).toFixed(1)),
            EQ003_volt: prev.EQ003_volt,
            EQ004_oil: Math.max(10, prev.EQ004_oil + eq004OilOffset)
          };
        });
      }, 1500);
    }

    try {
      ws = api.getTelemetryWebSocket();
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.telemetry && data.status) {
          setTelemetry(data.telemetry);
          setSensorStatus(data.status);
        }
      };
      ws.onerror = () => {
        console.warn("WebSocket telemetry error. Falling back to local simulation.");
        startLocalSimulation();
      };
      ws.onclose = () => {
        console.warn("WebSocket telemetry closed. Falling back to local simulation.");
        startLocalSimulation();
      };
    } catch {
      console.warn("Failed to initiate WebSocket. Falling back to local simulation.");
      startLocalSimulation();
    }

    return () => {
      if (ws) ws.close();
      if (fallbackInterval) clearInterval(fallbackInterval);
    };
  }, [sensorStatus]);

  const triggerAnomalie = async (machineCode: string, typeAnomalie: string) => {
    try {
      await api.triggerTelemetryAnomaly(machineCode);
      alert(t("iot.alertTriggered", { machineCode }));
      onRefreshTrigger();
    } catch {
      // Local fallback
      let targetSensor = "";
      let alertVal = 0;

      if (machineCode === "EQ-001") {
        targetSensor = "EQ001_temp";
        alertVal = 105.4;
      } else if (machineCode === "EQ-002") {
        targetSensor = "EQ002_vib";
        alertVal = 8.5;
      } else if (machineCode === "EQ-003") {
        targetSensor = "EQ003_volt";
        alertVal = 0.0;
      } else if (machineCode === "EQ-004") {
        targetSensor = "EQ004_oil";
        alertVal = 15;
      }

      setSensorStatus(prev => ({ ...prev, [targetSensor]: "ALERT" }));
      setTelemetry(prev => ({ ...prev, [targetSensor]: alertVal }));

      try {
        const eqList = await api.getEquipments();
        const machine = eqList.find((x: any) => x.equipment_id === machineCode);
        if (!machine) return;

        await api.createWorkOrder({
          title: `IoT Alerte Automatique: ${typeAnomalie} (${machineCode})`,
          description: `Créé automatiquement par le capteur IoT. Diagnostic: ${typeAnomalie}. Mesure anormale enregistrée.`,
          type: "Urgente",
          priority: "Critique",
          scheduled_date: new Date().toISOString(),
          estimated_duration: 1.5,
          equipment_id: machine.id,
          assigned_tech_id: 4,
          checklist_items: [
            { description: "Vérifier le capteur de télémétrie", checked: false, type: "checkbox" },
            { description: "Relever manuellement le paramètre critique", checked: false, type: "number", numeric_unit: targetSensor.includes("temp") ? "°C" : targetSensor.includes("vib") ? "mm/s" : "Vcc" },
            { description: "Effectuer la réparation", checked: false, type: "checkbox" },
            { description: "Valider le retour au statut normal", checked: false, type: "pass_fail" },
            { description: "Signature clôture", checked: false, type: "signature" }
          ]
        });
        alert(t("iot.alertTriggeredLocal"));
        onRefreshTrigger();
      } catch (err) {
        alert(t("iot.errorLocal", { message: (err as Error).message }));
      }
    }
  };

  const resetSensors = async () => {
    try {
      await api.resetTelemetry();
    } catch {
      console.warn("Could not reset telemetry on server. Doing local reset.");
    }
    setSensorStatus({
      EQ001_temp: "OK",
      EQ002_vib: "OK",
      EQ003_volt: "OK",
      EQ004_oil: "OK"
    });
    setTelemetry({
      EQ001_temp: 68.4,
      EQ001_press: 7.2,
      EQ002_vib: 1.8,
      EQ002_rpm: 1450,
      EQ003_curr: 12.4,
      EQ003_volt: 24.1,
      EQ004_oil: 82
    });
    onRefreshTrigger();
  };

  return (
    <div className="chart-card">
      <div className="chart-header">
        <div>
          <span className="chart-title">{t("iot.title")}</span>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
            {t("iot.subtitle")}
          </p>
        </div>
        <button className="btn btn-secondary" onClick={resetSensors} style={{ padding: '6px 12px', fontSize: '0.8rem' }}>
          🔄 {t("iot.resetButton")}
        </button>
      </div>

      <div className="iot-sim-section">
        {/* Compresseur */}
        <div className="iot-sensor-card">
          <div className="sensor-header">
            <span className="sensor-title">{t("iot.sensorEq001Title")}</span>
            <span className={`sensor-status ${sensorStatus.EQ001_temp.toLowerCase()}`}>
              {sensorStatus.EQ001_temp}
            </span>
          </div>
          <div className="sensor-value-row">
            <span className="sensor-value" style={{ color: sensorStatus.EQ001_temp === 'ALERT' ? 'var(--status-down)' : 'inherit' }}>
              {telemetry.EQ001_temp}
            </span>
            <span className="sensor-unit">°C</span>
          </div>
          <div className="sensor-value-row" style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            <span>{t("iot.pressureLabel")} <strong>{telemetry.EQ001_press}</strong> bar</span>
          </div>
          <button className="btn btn-secondary" style={{ padding: '4px 8px', fontSize: '0.75rem', marginTop: '10px' }} onClick={() => triggerAnomalie("EQ-001", "Surchauffe Carter Principal")}>
            🚨 {t("iot.simulateOverheat")}
          </button>
        </div>

        {/* Pompe */}
        <div className="iot-sensor-card">
          <div className="sensor-header">
            <span className="sensor-title">{t("iot.sensorEq002Title")}</span>
            <span className={`sensor-status ${sensorStatus.EQ002_vib.toLowerCase()}`}>
              {sensorStatus.EQ002_vib}
            </span>
          </div>
          <div className="sensor-value-row">
            <span className="sensor-value" style={{ color: sensorStatus.EQ002_vib === 'ALERT' ? 'var(--status-down)' : 'inherit' }}>
              {telemetry.EQ002_vib}
            </span>
            <span className="sensor-unit">mm/s</span>
          </div>
          <div className="sensor-value-row" style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            <span>{t("iot.speedLabel")} <strong>{telemetry.EQ002_rpm}</strong> RPM</span>
          </div>
          <button className="btn btn-secondary" style={{ padding: '4px 8px', fontSize: '0.75rem', marginTop: '10px' }} onClick={() => triggerAnomalie("EQ-002", "Vibrations anormales sur palier")}>
            🚨 {t("iot.simulateVibration")}
          </button>
        </div>

        {/* Robot ABB */}
        <div className="iot-sensor-card">
          <div className="sensor-header">
            <span className="sensor-title">{t("iot.sensorEq003Title")}</span>
            <span className={`sensor-status ${sensorStatus.EQ003_volt.toLowerCase()}`}>
              {sensorStatus.EQ003_volt}
            </span>
          </div>
          <div className="sensor-value-row">
            <span className="sensor-value" style={{ color: sensorStatus.EQ003_volt === 'ALERT' ? 'var(--status-down)' : 'inherit' }}>
              {telemetry.EQ003_volt}
            </span>
            <span className="sensor-unit">Vcc</span>
          </div>
          <div className="sensor-value-row" style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            <span>{t("iot.currentLabel")} <strong>{telemetry.EQ003_curr}</strong> A</span>
          </div>
          <button className="btn btn-secondary" style={{ padding: '4px 8px', fontSize: '0.75rem', marginTop: '10px' }} onClick={() => triggerAnomalie("EQ-003", "Court-Circuit Alimentation 24V")}>
            🚨 {t("iot.simulateShortCircuit")}
          </button>
        </div>

        {/* Convoyeur */}
        <div className="iot-sensor-card">
          <div className="sensor-header">
            <span className="sensor-title">{t("iot.sensorEq004Title")}</span>
            <span className={`sensor-status ${sensorStatus.EQ004_oil.toLowerCase()}`}>
              {sensorStatus.EQ004_oil}
            </span>
          </div>
          <div className="sensor-value-row">
            <span className="sensor-value" style={{ color: sensorStatus.EQ004_oil === 'ALERT' ? 'var(--status-down)' : 'inherit' }}>
              {telemetry.EQ004_oil}
            </span>
            <span className="sensor-unit">%</span>
          </div>
          <div className="sensor-value-row" style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            <span>{t("iot.oilLevelLabel")}</span>
          </div>
          <button className="btn btn-secondary" style={{ padding: '4px 8px', fontSize: '0.75rem', marginTop: '10px' }} onClick={() => triggerAnomalie("EQ-004", "Niveau d'huile critique")}>
            🚨 {t("iot.simulateOilLeak")}
          </button>
        </div>
      </div>
    </div>
  );
}
