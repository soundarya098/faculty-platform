import React from 'react';
import { FaCheckCircle, FaClock, FaEdit, FaExclamationTriangle, FaSearch, FaUserGraduate, FaFileAlt } from 'react-icons/fa';

const TrackApplication = ({ status, isSubmitted, applicantRemark }) => {

    const stages = [
        {
            id: "draft",
            label: "Application Started",
            description: "You have successfully registered and started your application.",
            icon: <FaEdit />,
            isCompleted: true,
            isCurrent: !isSubmitted
        },
        {
            id: "submitted",
            label: "Submission Received",
            description: "Your application has been received and is in the queue for initial check.",
            icon: <FaFileAlt />,
            isCompleted: isSubmitted,
            isCurrent: status === "pending"
        },
        {
            id: "review",
            label: "Initial Screening",
            description: "Recruitment cell is verifying your primary details and documents.",
            icon: <FaSearch />,
            isCompleted: ["seen", "need_correction", "approved", "rejected"].includes(status),
            isCurrent: status === "seen",
            isWarning: status === "need_correction"
        },
        {
            id: "department",
            label: "Departmental Review",
            description: "Shortlisted applications are forwarded to the respective department for technical review.",
            icon: <FaUserGraduate />,
            isCompleted: ["approved", "rejected"].includes(status),
            isCurrent: false, // In this demo, we move quickly to decision
        },
        {
            id: "outcome",
            label: "Final Outcome",
            description: status === "approved" ? "Congratulations! You have been shortlisted for the interview." :
                status === "rejected" ? "We regret to inform you that your application was not shortlisted." :
                    "Final decision will be communicated via email.",
            icon: <FaCheckCircle />,
            isCompleted: ["approved", "rejected"].includes(status),
            isCurrent: ["approved", "rejected"].includes(status)
        }
    ];

    return (
        <div className="track-application-container animate-fade-in py-2">
            <div className="card border-0 shadow-sm rounded-4 overflow-hidden bg-white mb-4">
                <div className="card-header bg-primary text-white p-4 border-0">
                    <div className="d-flex justify-content-between align-items-center">
                        <div>
                            <h4 className="fw-bold mb-1">Track Your Application</h4>
                            <p className="mb-0 opacity-75 small">Application No: FAC-2026-X7R9</p>
                        </div>
                        <div className={`px-4 py-2 rounded-pill small fw-bold shadow-sm ${status === 'approved' ? 'bg-success text-white' :
                            status === 'rejected' ? 'bg-danger text-white' :
                                status === 'need_correction' ? 'bg-warning text-dark' :
                                    'bg-warning text-dark'
                            }`}>
                            Current Status: {status?.replace('_', ' ').toUpperCase() || 'DRAFT'}
                        </div>
                    </div>
                </div>

                <div className="card-body p-4 p-md-5">
                    <div className="timeline">
                        {stages.map((stage, index) => (
                            <div key={stage.id} className={`timeline-item d-flex gap-4 pb-5 position-relative ${index === stages.length - 1 ? 'mb-0' : ''}`}>
                                {/* Connecting Line */}
                                {index < stages.length - 1 && (
                                    <div className={`position-absolute h-100 border-start border-2 opacity-25`}
                                        style={{ left: '19px', top: '40px', borderColor: stage.isCompleted ? '#0d6efd' : '#dee2e6' }}></div>
                                )}

                                {/* Icon Hub */}
                                <div className={`timeline-icon-wrapper rounded-circle d-flex align-items-center justify-content-center shadow-sm z-1
                    ${stage.isCurrent ? 'bg-primary text-white animate-pulse' :
                                        stage.isWarning ? 'bg-warning text-dark' :
                                            stage.isCompleted ? 'bg-primary text-white' : 'bg-light text-muted'}`}
                                    style={{ width: '40px', height: '40px', flexShrink: 0 }}>
                                    {stage.isCompleted && !stage.isCurrent && !stage.isWarning ? <FaCheckCircle size={20} /> : stage.icon}
                                </div>

                                {/* Content */}
                                <div className="timeline-content">
                                    <h6 className={`fw-bold mb-1 ${stage.isCurrent ? 'text-primary' : (stage.isCompleted ? 'text-dark' : 'text-muted')}`}>
                                        {stage.label}
                                    </h6>
                                    <p className="small text-secondary mb-0">
                                        {stage.description}
                                    </p>

                                    {stage.isCurrent && stage.id === "submitted" && (
                                        <div className="badge bg-info-subtle text-info mt-2 px-3 py-2 rounded-3 d-inline-flex align-items-center gap-2">
                                            <FaClock /> Estimated processing: 7-10 working days
                                        </div>
                                    )}

                                    {stage.isWarning && (
                                        <div className="alert alert-warning border-warning-subtle mt-3 p-3 rounded-3 d-flex align-items-start gap-3">
                                            <FaExclamationTriangle className="mt-1" />
                                            <div>
                                                <strong className="d-block mb-1 small text-uppercase">Correction Requested</strong>
                                                <p className="mb-0 small">{applicantRemark || "Please check the individual sections for remarks and resubmit."}</p>
                                            </div>
                                        </div>
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                <div className="card-footer bg-light border-0 p-4 text-center">
                    <p className="text-muted small mb-0">
                        For any queries regarding your application, please contact <a href="mailto:recruitment@faculty.edu" className="fw-bold">recruitment@faculty.edu</a>
                    </p>
                </div>
            </div>

            <style>{`
        .animate-pulse {
          animation: pulse-blue 2s infinite;
        }
        @keyframes pulse-blue {
          0% { box-shadow: 0 0 0 0 rgba(13, 110, 253, 0.4); }
          70% { box-shadow: 0 0 0 10px rgba(13, 110, 253, 0); }
          100% { box-shadow: 0 0 0 0 rgba(13, 110, 253, 0); }
        }
      `}</style>
        </div>
    );
};

export default TrackApplication;
