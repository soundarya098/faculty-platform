import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { jsPDF } from "jspdf";
import autoTable from 'jspdf-autotable';
import {
  FaArrowLeft, FaArrowRight, FaSave, FaEdit, FaHome,
  FaSignOutAlt, FaUserShield, FaFileDownload, FaUniversity,
  FaUser, FaGraduationCap, FaBookOpen, FaBriefcase,
  FaMicroscope, FaUsers, FaFileUpload, FaCheckCircle,
  FaExclamationCircle, FaSearch
} from 'react-icons/fa';
import './App.css';


// Component Imports
import PersonalDetails from './components/PersonalDetails';
import AcademicRecord from './components/AcademicRecord';
import Publications from './components/Publications';
import Employment from './components/Employment';
import Referees from './components/Referees';
import Research from './components/Research';
import Documents from './components/Documents';
import ReviewSubmit from './components/ReviewSubmit';
import Dashboard from './components/Dashboard';
import AdminDashboard from './components/AdminDashboard';
import Login from './components/Login';
import TrackApplication from "./components/TrackApplication";
import ForcedPasswordReset from './components/ForcedPasswordReset';
import FacultyDashboard from './components/FacultyDashboard'; // Imported FacultyDashboard

export const COUNTRY_DATA = [
  { code: '+91', name: 'India', pattern: /^\d{10}$/, length: 10, placeholder: '10-digit mobile' },
  { code: '+1', name: 'USA', pattern: /^\d{10}$/, length: 10, placeholder: '10-digit mobile' },
  { code: '+44', name: 'UK', pattern: /^\d{10}$/, length: 10, placeholder: '10-digit mobile' },
  { code: '+61', name: 'Australia', pattern: /^\d{9}$/, length: 9, placeholder: '9-digit mobile' },
  { code: '+971', name: 'UAE', pattern: /^\d{9}$/, length: 9, placeholder: '9-digit mobile' },
  { code: '+65', name: 'Singapore', pattern: /^\d{8}$/, length: 8, placeholder: '8-digit mobile' },
];

function App() {
  const [userRole, setUserRole] = useState(sessionStorage.getItem('userRole'));
  const [mustReset, setMustReset] = useState(sessionStorage.getItem('mustReset') === 'true');
  const [userEmail, setUserEmail] = useState(sessionStorage.getItem('userEmail'));
  const [view, setView] = useState(sessionStorage.getItem('userView') || 'login'); // Default to login view if no session
  const [currentStep, setCurrentStep] = useState(0);
  const [isSubmitted, setIsSubmitted] = useState(false);
  const [loading, setLoading] = useState(true);
  const [allApplications, setAllApplications] = useState([]);
  const [applicationId, setApplicationId] = useState(sessionStorage.getItem('applicationId'));

  // Form States
  const [formData, setFormData] = useState({
    fullName: '', guardianName: '', email: '', mobile: '', mobileCode: '+91', gender: '',
    category: '', isDisabled: '', nationality: '', dob: '', maritalStatus: '',
    currentAddress: '', permanentAddress: '', idNumber: '', phdTitle: '',
    phdUniv: '', phdVivaDate: '', phdStatus: '', specialization: '',
    researchInterests: '', teachingStatement: '', researchStatement: '', suitabilityStatement: '',
    // Document URLs will be stored here from the Documents component
    profilePhoto: '', cv: '', tenthMarksheet: '', twelfthMarksheet: '', ugDegree: '', pgDegree: '', phdDegree: '',
    needsReferees: '', hasNoEmployment: '', hasNoPublications: ''
  });

  const [academics, setAcademics] = useState([{ degree: '', univ: '', yearOfPassing: '', result: '' }]);
  const [publications, setPublications] = useState([{ title: '', journal: '', year: '', impact: '' }]);
  const [employment, setEmployment] = useState([{ org: '', post: '', from: '', to: '' }]);
  const [research, setResearch] = useState([{ title: '', agency: '', period: '', amount: '', status: '' }]);
  const [referees, setReferees] = useState([
    { name: '', designation: '', org: '', email: '', phone: '', phoneCode: '+91' }
  ]);

  const [corrections, setCorrections] = useState({}); // { Section: { field: remark } }
  const [verification, setVerification] = useState({});
  const [resubmitting, setResubmitting] = useState(false);
  const [errors, setErrors] = useState({}); // { fieldId: errorMessage }
  const [isStepValid, setIsStepValid] = useState(false);
  const [showValidation, setShowValidation] = useState(false);

  // Django Backend API
  const API_URL = "http://localhost:8000/api/applications/";

  const steps = [
    "Personal Information", "Academic Qualifications", "Publications",
    "Employment History", "Research & Projects", "Referees", "Documents", "Final Review"
  ];

  const stepIcons = [
    <FaUser />, <FaGraduationCap />, <FaBookOpen />, <FaBriefcase />,
    <FaMicroscope />, <FaUsers />, <FaFileUpload />, <FaCheckCircle />
  ];

  const fetchLatestStatus = async () => {
    const userEmail = sessionStorage.getItem('userEmail');
    const role = sessionStorage.getItem('userRole');

    if (role === 'user') {
      try {
        const res = await axios.get(`${API_URL}me/`, { withCredentials: true });
        const myData = res.data;

        if (myData && myData.application_found !== false) {
          // Update status/remarks
          setFormData(prev => {
            if (prev.status !== myData.status || prev.applicant_remark !== myData.applicant_remark) {
              return { ...prev, status: myData.status, applicant_remark: myData.applicant_remark };
            }
            return prev;
          });

          setApplicationId(myData.id);
          setIsSubmitted(myData.isSubmitted || false);
          setVerification(myData.verification || {});

          // Fetch corrections if needed
          if (myData.status === 'need_correction') {
            const corrRes = await axios.get(`${API_URL}${myData.id}/corrections/`, { withCredentials: true });
            const corrMap = {}; // flat: { fieldKey: adminRemark }
            const correctionsList = corrRes.data.corrections || [];
            correctionsList.forEach(c => {
              corrMap[c.field_name] = c.admin_remark; // each component reads corrections[fieldKey]
            });
            setCorrections(corrMap);
          } else {
            setCorrections({});
          }
        }
      } catch (err) {
        console.error("Polling Error:", err);
      }
    }
  };

  useEffect(() => {
    const role = sessionStorage.getItem('userRole');

    // Initial Fetch
    if (role === 'user') {
      axios.get(`${API_URL}me/`, { withCredentials: true })
        .then(async res => {
          const myData = res.data;

          if (myData && myData.application_found !== false) {
            setAllApplications([myData]); // App expectations
            setApplicationId(myData.id);
            setIsSubmitted(myData.isSubmitted || false);
            setVerification(myData.verification || {});

            const initialFormData = {
              ...formData,
              ...(myData.formData || {}),
              email: myData.email || userEmail,
              status: myData.status,
              applicant_remark: myData.applicant_remark,
              idNumber: myData.formData?.idNumber || ''
            };

            setFormData(initialFormData);
            setAcademics(myData.academics || academics);
            setPublications(myData.publications || publications);
            setResearch(myData.research || research);
            setEmployment(myData.employment || employment);
            setReferees(myData.referees || referees);
            setLoading(false);

            // Fetch corrections if needed
            if (myData.status === 'need_correction') {
              const corrRes = await axios.get(`${API_URL}${myData.id}/corrections/`, { withCredentials: true });
              const corrMap = {}; // flat: { fieldKey: adminRemark }
              const correctionsList = corrRes.data.corrections || [];
              correctionsList.forEach(c => {
                corrMap[c.field_name] = c.admin_remark;
              });
              setCorrections(corrMap);
            }
          } else {
            setFormData(prev => ({ ...prev, email: userEmail }));
            setLoading(false);
          }
        })
        .catch(err => {
          console.error("Django API Error:", err);
          setLoading(false);
        });

      // SETUP POLLING (Every 5 seconds for "real-time" sync)
      const interval = setInterval(fetchLatestStatus, 5000);
      return () => clearInterval(interval);
    } else {
      setLoading(false);
    }
  }, [userRole]);

  useEffect(() => {
    // Global interceptor for session expiry (401 Unauthorized)
    const interceptor = axios.interceptors.response.use(
      (response) => response,
      (error) => {
        if (error.response && error.response.status === 401) {
          handleLogout();
        }
        return Promise.reject(error);
      }
    );
    return () => axios.interceptors.response.eject(interceptor);
  }, []);

  /* ================= VALIDATION LOGIC ================= */
  const validateCurrentStep = () => {
    const newErrors = { ...errors };
    const stepName = steps[currentStep];
    let isValid = true;

    // Clear previous errors for current section only
    const sectionPrefixMap = {
      "Personal Information": ['fullName', 'guardianName', 'mobile', 'dob', 'gender', 'maritalStatus', 'nationality', 'category', 'isDisabled', 'idNumber', 'currentAddress', 'permanentAddress', 'profilePhoto'],
      "Academic Qualifications": ['academics_'],
      "Employment History": ['employment_'],
      "Publications": ['publications_'],
      "Research & Projects": ['research_', 'specialization', 'researchInterests', 'teachingStatement', 'researchStatement', 'suitabilityStatement'],
      "Referees": ['referees_'],
      "Documents": ['profilePhoto', 'cv', 'tenthMarksheet', 'twelfthMarksheet', 'ugDegree', 'pgDegree', 'idProof', 'expCerts', 'phdDegree']
    };

    const targetFields = sectionPrefixMap[stepName] || [];

    // Remove errors for these fields specifically to recalculate
    Object.keys(newErrors).forEach(errKey => {
      if (targetFields.some(prefix => errKey.startsWith(prefix))) {
        delete newErrors[errKey];
      }
    });

    if (stepName === "Personal Information") {
      const required = ['fullName', 'guardianName', 'mobile', 'dob', 'gender', 'maritalStatus', 'nationality', 'category', 'isDisabled', 'idNumber', 'currentAddress', 'permanentAddress', 'profilePhoto'];
      required.forEach(f => {
        if (!formData[f]) {
          newErrors[f] = "This field is required. Please fill out this field.";
          isValid = false;
        }
      });

      // Mobile format validation
      if (formData.mobile) {
        const rule = COUNTRY_DATA.find(c => c.code === formData.mobileCode);
        const pattern = rule ? rule.pattern : /^\d{10}$/;
        if (!pattern.test(formData.mobile)) {
          newErrors['mobile'] = `Invalid mobile format for ${rule?.name || 'selected country'}. ${rule?.placeholder || '10 digits required'}.`;
          isValid = false;
        }
      }
      // Email format validation
      if (formData.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
        newErrors['email'] = "Please enter a valid email address (e.g., example@gmail.com).";
        isValid = false;
      }
    } else if (stepName === "Academic Qualifications") {
      // 1. Validate PhD Status
      if (!formData.phdStatus) {
        newErrors['phdStatus'] = "Please select your PhD status.";
        isValid = false;
      } else if (formData.phdStatus === 'Awarded') {
        ['phdTitle', 'phdUniv', 'phdVivaDate'].forEach(f => {
          if (!formData[f]) {
            newErrors[f] = "This field is required for awarded PhD.";
            isValid = false;
          }
        });
      }

      // 2. Validate Academics Array (at least 10th is usually expected, but we'll check all entries present)
      if (!academics || academics.length === 0 || !academics[0].degree) {
        newErrors['academics_0_degree'] = "At least one academic record is required.";
        isValid = false;
      }

      academics.forEach((item, index) => {
        ['degree', 'univ', 'yearOfPassing', 'result'].forEach(f => {
          if (!item[f]) {
            newErrors[`academics_${index}_${f}`] = "Required.";
            isValid = false;
          }
        });
      });
    } else if (stepName === "Employment History") {
      // Employment is often optional, but if they start an entry, it should be complete.
      // Or if the platform requires at least one, we check academics[0].
      employment.forEach((item, index) => {
        const hasData = Object.values(item).some(v => v);
        if (hasData) {
          ['org', 'post', 'from', 'to'].forEach(f => {
            if (!item[f]) {
              newErrors[`employment_${index}_${f}`] = "Required.";
              isValid = false;
            }
          });
        }
      });
    } else if (stepName === "Publications") {
      publications.forEach((item, index) => {
        const hasData = Object.values(item).some(v => v);
        if (hasData) {
          ['title', 'journal', 'year', 'impact'].forEach(f => {
            if (!item[f]) {
              newErrors[`publications_${index}_${f}`] = "Required.";
              isValid = false;
            }
          });
        }
      });
    } else if (stepName === "Research & Projects") {
      // Statements & Specialization are Mandatory
      const required = ['specialization', 'researchInterests', 'teachingStatement', 'researchStatement', 'suitabilityStatement'];
      required.forEach(f => {
        if (!formData[f]) {
          newErrors[f] = "Required. Please provide this information.";
          isValid = false;
        }
      });

      // Projects (Optional array but complete if started)
      research.forEach((item, index) => {
        const hasData = Object.values(item).some(v => v);
        if (hasData) {
          ['title', 'agency', 'period', 'amount', 'status'].forEach(f => {
            if (!item[f]) {
              newErrors[`research_${index}_${f}`] = "Required.";
              isValid = false;
            }
          });
        }
      });
    } else if (stepName === "Referees") {
      if (formData.needsReferees === 'Yes') {
        const hasAnyRef = referees.some(r => r.name || r.email);
        if (!hasAnyRef) {
          newErrors['referees_0_name'] = "Please provide at least one referee if you selected 'Yes'.";
          isValid = false;
        } else {
          referees.forEach((ref, index) => {
            // Exclude phoneCode from hasData check — it defaults to '+91' even on empty slots
            const hasData = Object.entries(ref).some(([k, v]) => k !== 'phoneCode' && v);
            if (hasData) {
              ['name', 'designation', 'org', 'email', 'phone'].forEach(f => {
                if (!ref[f]) {
                  newErrors[`referees_${index}_${f}`] = "Required.";
                  isValid = false;
                }
              });

              // Referee Phone validation
              if (ref.phone) {
                const rule = COUNTRY_DATA.find(c => c.code === (ref.phoneCode || '+91'));
                if (rule && !rule.pattern.test(ref.phone)) {
                  newErrors[`referees_${index}_phone`] = `Invalid format for ${rule.name}.`;
                  isValid = false;
                }
              }
            }
          });
        }
      }
    } else if (stepName === "Documents") {
      const requiredDocs = ['profilePhoto', 'cv', 'tenthMarksheet', 'twelfthMarksheet', 'ugDegree', 'pgDegree', 'idProof'];
      // phdDegree is required only if phdStatus is Awarded
      if (formData.phdStatus === 'Awarded') requiredDocs.push('phdDegree');

      requiredDocs.forEach(doc => {
        if (!formData[doc]) {
          newErrors[doc] = "Document upload is required.";
          isValid = false;
        }
      });
    }

    setErrors(newErrors);
    setIsStepValid(isValid);
    return isValid;
  };

  useEffect(() => {
    if (view === 'form') {
      validateCurrentStep();
    }
  }, [formData, academics, publications, employment, research, referees, currentStep, view]);

  useEffect(() => {
    // Reset validation visibility when moving to a new step
    setShowValidation(false);
  }, [currentStep]);

  const validateForm = () => {
    const newErrors = {};
    let isValid = true;

    // 1. Personal Details
    const personalRequired = ['fullName', 'guardianName', 'mobile', 'dob', 'gender', 'maritalStatus', 'nationality', 'category', 'isDisabled', 'idNumber', 'currentAddress', 'permanentAddress', 'profilePhoto'];
    personalRequired.forEach(f => {
      if (!formData[f]) {
        newErrors[f] = "Required";
        isValid = false;
      }
    });

    if (formData.mobile) {
      const rule = COUNTRY_DATA.find(c => c.code === formData.mobileCode);
      const pattern = rule ? rule.pattern : /^\d{10}$/;
      if (!pattern.test(formData.mobile)) {
        newErrors['mobile'] = `Invalid mobile format for ${rule?.name || 'selected country'}.`;
        isValid = false;
      }
    }
    if (formData.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
      newErrors['email'] = "Invalid email format";
      isValid = false;
    }

    // 2. Academic Record
    if (!formData.phdStatus) {
      newErrors['phdStatus'] = "Required";
      isValid = false;
    } else if (formData.phdStatus === 'Awarded') {
      ['phdTitle', 'phdUniv', 'phdVivaDate'].forEach(f => {
        if (!formData[f]) {
          newErrors[f] = "Required";
          isValid = false;
        }
      });
    }

    if (!academics || academics.length === 0 || !academics[0].degree) {
      newErrors['academics_0_degree'] = "Required";
      isValid = false;
    } else {
      academics.forEach((item, index) => {
        ['degree', 'univ', 'yearOfPassing', 'result'].forEach(f => {
          if (!item[f]) {
            newErrors[`academics_${index}_${f}`] = "Required";
            isValid = false;
          }
        });
      });
    }

    // 3. Employment History (Complete if started)
    employment.forEach((item, index) => {
      const hasData = Object.values(item).some(v => v);
      if (hasData) {
        ['org', 'post', 'from', 'to'].forEach(f => {
          if (!item[f]) {
            newErrors[`employment_${index}_${f}`] = "Required";
            isValid = false;
          }
        });
      }
    });

    // 4. Publications (Complete if started)
    publications.forEach((item, index) => {
      const hasData = Object.values(item).some(v => v);
      if (hasData) {
        ['title', 'journal', 'year'].forEach(f => {
          if (!item[f]) {
            newErrors[`publications_${index}_${f}`] = "Required";
            isValid = false;
          }
        });
      }
    });

    // 5. Research & Projects (Mandatory statements + Projects if started)
    const researchRequired = ['specialization', 'researchInterests', 'teachingStatement', 'researchStatement', 'suitabilityStatement'];
    researchRequired.forEach(f => {
      if (!formData[f]) {
        newErrors[f] = "Required";
        isValid = false;
      }
    });

    research.forEach((item, index) => {
      const hasData = Object.values(item).some(v => v);
      if (hasData) {
        ['title', 'agency', 'period', 'amount', 'status'].forEach(f => {
          if (!item[f]) {
            newErrors[`research_${index}_${f}`] = "Required";
            isValid = false;
          }
        });
      }
    });

    // 6. Referees
    if (formData.needsReferees === 'Yes') {
      const hasAnyRef = referees.some(r => r.name || r.email);
      if (!hasAnyRef) {
        newErrors['referees_0_name'] = "Required";
        isValid = false;
      } else {
        referees.forEach((ref, index) => {
          const hasData = Object.values(ref).some(v => v);
          if (hasData) {
            ['name', 'designation', 'org', 'email', 'phone'].forEach(f => {
              if (!ref[f]) {
                newErrors[`referees_${index}_${f}`] = "Required";
                isValid = false;
              }
            });

            // Strict validation for Referees
            if (ref.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(ref.email)) {
              newErrors[`referees_${index}_email`] = "Invalid email format";
              isValid = false;
            }
            if (ref.phone && !/^\d{10}$/.test(ref.phone)) {
              newErrors[`referees_${index}_phone`] = "Must be 10 digits";
              isValid = false;
            }
          }
        });
      }
    }

    // 7. Documents
    const requiredDocs = ['profilePhoto', 'cv', 'tenthMarksheet', 'twelfthMarksheet', 'ugDegree', 'pgDegree', 'idProof'];
    if (formData.phdStatus === 'Awarded') requiredDocs.push('phdDegree');

    requiredDocs.forEach(doc => {
      if (!formData[doc]) {
        newErrors[doc] = "Required";
        isValid = false;
      }
    });

    setErrors(newErrors);
    return isValid;
  };

  const isSectionComplete = (stepName) => {
    if (!formData) return false;

    switch (stepName) {
      case "Personal Information":
        const personalRequired = ['fullName', 'guardianName', 'mobile', 'dob', 'gender', 'maritalStatus', 'nationality', 'category', 'isDisabled', 'idNumber', 'currentAddress', 'permanentAddress', 'profilePhoto'];
        return personalRequired.every(f => !!formData[f]);

      case "Academic Qualifications":
        if (!formData.phdStatus) return false;
        if (formData.phdStatus === 'Awarded') {
          if (!formData.phdTitle || !formData.phdUniv || !formData.phdVivaDate) return false;
        }
        return academics?.length > 0 && !!academics[0].degree;

      case "Employment History":
        if (formData.hasNoEmployment === 'Yes') return true;
        if (formData.hasNoEmployment === 'No') {
          return employment?.length > 0 && !!employment[0].org && !!employment[0].post;
        }
        return false;

      case "Publications":
        if (formData.hasNoPublications === 'Yes') return true;
        if (formData.hasNoPublications === 'No') {
          return publications?.length > 0 && !!publications[0].title && !!publications[0].journal;
        }
        return false;

      case "Research & Projects":
        const researchRequired = ['specialization', 'researchInterests', 'teachingStatement', 'researchStatement', 'suitabilityStatement'];
        return researchRequired.every(f => !!formData[f]);

      case "Referees":
        if (formData.needsReferees === 'Yes') {
          return referees?.length > 0 && !!referees[0].name && !!referees[0].email;
        }
        return formData.needsReferees === 'No';

      case "Documents":
        const requiredDocs = ['profilePhoto', 'cv', 'tenthMarksheet', 'twelfthMarksheet', 'ugDegree', 'pgDegree', 'idProof'];
        if (formData.phdStatus === 'Awarded') requiredDocs.push('phdDegree');
        return requiredDocs.every(f => !!formData[f]);

      case "Final Review":
        return false; // Submission step

      default:
        return false;
    }
  };


  /**
   * syncWithDB handles both partial saves and the final submission
   * @param {boolean} final - If true, marks application as submitted
   */
  const syncWithDB = async (final = false) => {
    setShowValidation(true); // Always show red indicators when an action (Save/Next) is attempted
    try {
      const cleanFormData = { ...formData };

      const payload = {
        id: applicationId || null,
        formData: cleanFormData,
        academics,
        publications,
        research,
        employment,
        referees,
        submittedAt: new Date().toISOString(),
        isSubmitted: final ? true : isSubmitted
      };

      const response = await axios.post(API_URL, payload, { withCredentials: true });

      if (response.status === 200 || response.status === 201) {
        if (final) {
          // CHECK VALIDATION ON FINAL SUBMISSION
          if (!validateForm()) {
            alert("Your application is incomplete. Please complete all required sections before submitting.");
            return false;
          }
        }

        if (!applicationId && response.data.id) {
          setApplicationId(response.data.id);
          sessionStorage.setItem('applicationId', response.data.id);
        }

        if (final) {
          setIsSubmitted(true);
          setFormData(prev => ({ ...prev, status: 'pending' }));
          alert("Application Submitted Successfully!");
        } else {
          alert("Progress Saved Successfully!");
        }

        // Immediate fetch to sync any server-side changes (like auto-calculated fields)
        fetchLatestStatus();
        return true;
      }
    } catch (error) {
      console.error("Error syncing to DB:", error);
      const msg = error.response?.data?.error || "Database error. Please ensure the backend is running.";
      alert(msg);
      return false;
    }
  };

  const handleResubmit = async () => {
    if (!window.confirm("Are you sure you want to resubmit your application?")) return;

    setResubmitting(true);
    try {
      // 1. First, save the current state
      await syncWithDB(false);

      // 2. Collect current values for all corrected fields
      // corrections is now a flat { fieldKey: adminRemark } map
      const correctedFields = {};
      Object.keys(corrections).forEach(fieldKey => {
        let value = null;

        if (fieldKey.includes('_')) {
          const parts = fieldKey.split('_');
          const root = parts[0];
          const index = parseInt(parts[1]);
          const subKey = parts.slice(2).join('_');

          const dataMap = { academics, employment, publications, research, referees };
          if (dataMap[root] && dataMap[root][index]) {
            value = dataMap[root][index][subKey];
          }
        } else if (formData[fieldKey] !== undefined) {
          value = formData[fieldKey];
        }

        if (value !== undefined && value !== null) {
          correctedFields[fieldKey] = value;
        }
      });

      // 3. Submit
      await axios.post(`${API_URL}${applicationId}/resubmit/`, {
        correction_data: correctedFields
      }, { withCredentials: true });

      alert("Application Resubmitted Successfully!");
      fetchLatestStatus();
      setView('track'); // Take user to track view to see confirmation
    } catch (err) {
      console.error(err);
      alert("Failed to resubmit. Please try again.");
    } finally {
      setResubmitting(false);
    }
  };

  const handleInput = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  // Sync state to localStorage
  useEffect(() => {
    if (userRole) {
      sessionStorage.setItem('userRole', userRole);
    } else {
      sessionStorage.removeItem('userRole');
    }
  }, [userRole]);

  useEffect(() => {
    sessionStorage.setItem('userView', view);
  }, [view]);

  const resetAppState = () => {
    setFormData({
      fullName: '', guardianName: '', email: '', mobile: '', mobileCode: '+91', gender: '',
      category: '', isDisabled: '', nationality: '', dob: '', maritalStatus: '',
      currentAddress: '', permanentAddress: '', idNumber: '', phdTitle: '',
      phdUniv: '', phdVivaDate: '', phdStatus: '', specialization: '',
      researchInterests: '', teachingStatement: '', researchStatement: '', suitabilityStatement: '',
      profilePhoto: '', cv: '', tenthMarksheet: '', twelfthMarksheet: '', ugDegree: '', pgDegree: '', phdDegree: '',
      needsReferees: '', hasNoEmployment: '', hasNoPublications: ''
    });
    setAcademics([{ degree: '', univ: '', yearOfPassing: '', result: '' }]);
    setPublications([{ title: '', journal: '', year: '', impact: '' }]);
    setEmployment([{ org: '', post: '', from: '', to: '' }]);
    setResearch([{ title: '', agency: '', period: '', amount: '', status: '' }]);
    setReferees([{ name: '', designation: '', org: '', email: '', phone: '', phoneCode: '+91' }]);
    setCorrections({});
    setVerification({});
    setIsSubmitted(false);
    setApplicationId(null);
    setShowValidation(false);
    setErrors({});
    setCurrentStep(0);
  };

  const handleLogout = () => {
    resetAppState();
    setUserRole(null);
    setView('login');
    sessionStorage.clear();
  };

  const getBase64FromUrl = (url) => {
    return new Promise((resolve, reject) => {
      // Use an Image element + canvas to handle cross-origin/auth URLs
      const img = new window.Image();
      img.crossOrigin = 'use-credentials';
      img.onload = () => {
        const canvas = document.createElement('canvas');
        canvas.width = img.naturalWidth;
        canvas.height = img.naturalHeight;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0);
        resolve(canvas.toDataURL('image/jpeg', 0.92));
      };
      img.onerror = () => {
        // Fallback: try credentialed fetch
        fetch(url, { credentials: 'include' })
          .then(r => r.blob())
          .then(blob => {
            const reader = new FileReader();
            reader.onloadend = () => resolve(reader.result);
            reader.onerror = reject;
            reader.readAsDataURL(blob);
          })
          .catch(reject);
      };
      img.src = url;
    });
  };

  /**
   * handleFileUpload: Uploads documents to PostgreSQL via Django backend
   */
  const handleFileUpload = async (name, file) => {
    let currentAppId = applicationId;

    // If no applicationId yet, silently create an application record first
    if (!currentAppId) {
      try {
        const payload = {
          id: null,
          formData: { ...formData },
          academics,
          publications,
          research,
          employment,
          referees,
          submittedAt: new Date().toISOString(),
          isSubmitted: false
        };
        const response = await axios.post(API_URL, payload, { withCredentials: true });
        if ((response.status === 200 || response.status === 201) && response.data.id) {
          currentAppId = response.data.id;
          setApplicationId(currentAppId);
          sessionStorage.setItem('applicationId', currentAppId);
        } else {
          alert("Could not create application record. Please save your progress first.");
          return null;
        }
      } catch (err) {
        console.error("Auto-save before upload failed:", err);
        alert("Failed to auto-save. Please click 'Save & Continue' on any step first.");
        return null;
      }
    }

    console.log(`Uploading ${name} to Postgres:`, file.name);
    const uploadData = new FormData();
    uploadData.append('document', file);
    uploadData.append('application_id', currentAppId);

    try {
      const response = await axios.post('http://localhost:8000/api/applications/upload-doc/', uploadData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        withCredentials: true
      });

      if (response.status === 200) {
        const fileUrl = response.data.location; // retrieval URL from Django
        setFormData(prev => ({ ...prev, [name]: fileUrl }));
        return fileUrl;
      }
    } catch (error) {
      console.error(`Upload failed for ${name}:`, error);
      alert(`Upload failed for ${file.name}. Ensure backend is running.`);
      return null;
    }
  };





  const downloadPDF = async () => {
    const doc = new jsPDF("p", "mm", "a4");
    const pageWidth = doc.internal.pageSize.getWidth();
    const pageHeight = doc.internal.pageSize.getHeight();
    let yPosition = 20;

    // --- 🏷️ HELPER: SECTION HEADER ---
    const addSectionHeader = (title) => {
      doc.setFont("helvetica", "bold");
      doc.setFontSize(12);
      doc.setTextColor(40, 44, 52);
      doc.text(title, 15, yPosition);
      yPosition += 2;
      doc.setDrawColor(200, 200, 200);
      doc.line(15, yPosition, pageWidth - 15, yPosition);
      yPosition += 8;
    };


    // ===================================================================
    // PDF HEADER — Two-column layout
    // Left : University name / form title / App No / Date
    // Right: Passport photo (fixed 35×42 mm, top-right)
    // ===================================================================

    // --- Photo constants (right column, anchored to page) ---
    const photoW = 35;
    const photoH = 42;
    const photoX = pageWidth - 15 - photoW; // 15 mm right margin
    const photoY = 10;                        // 10 mm from top

    // --- 1. University title (full width, centred in left-column space) ---
    const leftColRight = photoX - 5; // left column ends 5 mm before photo
    const leftColCentre = (15 + leftColRight) / 2;

    doc.setFont("helvetica", "bold");
    doc.setFontSize(16);
    doc.setTextColor(0, 0, 0);
    doc.text("GOVERNMENT UNIVERSITY", leftColCentre, 18, { align: "center" });

    doc.setFontSize(10);
    doc.setFont("helvetica", "normal");
    doc.setTextColor(60, 60, 60);
    doc.text("FACULTY RECRUITMENT APPLICATION FORM – 2026", leftColCentre, 25, { align: "center" });

    // --- 2. App No + Date rows (left column) ---
    const labelX = 15;
    const valueX = 45;
    const appNo = `FAC-2026-${formData.idNumber?.slice(-6) || "DRAFT"}`;
    const dateStr = new Date().toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });

    doc.setFont("helvetica", "bold");
    doc.setFontSize(9);
    doc.setTextColor(0, 0, 0);
    doc.text("App No :", labelX, 34);
    doc.setFont("helvetica", "normal");
    doc.text(appNo, valueX, 34);

    doc.setFont("helvetica", "bold");
    doc.text("Date    :", labelX, 40);
    doc.setFont("helvetica", "normal");
    doc.text(dateStr, valueX, 40);

    // --- 3. Passport photo (right column) ---
    if (formData.profilePhoto) {
      try {
        const base64Img = await getBase64FromUrl(formData.profilePhoto);
        const imgFormat = base64Img.startsWith("data:image/png") ? "PNG" : "JPEG";
        doc.addImage(base64Img, imgFormat, photoX, photoY, photoW, photoH);
      } catch (e) {
        console.warn("Photo could not be embedded in PDF:", e);
        doc.setFontSize(7);
        doc.setTextColor(150, 150, 150);
        doc.text("Photo\nUnavailable", photoX + photoW / 2, photoY + photoH / 2 - 2, { align: "center" });
        doc.setTextColor(0, 0, 0);
      }
    }
    // Photo border box (always drawn)
    doc.setDrawColor(80, 80, 80);
    doc.setLineWidth(0.4);
    doc.rect(photoX, photoY, photoW, photoH);
    // "Passport Photo" caption below the box
    doc.setFontSize(6.5);
    doc.setTextColor(100, 100, 100);
    doc.text("Passport Photo", photoX + photoW / 2, photoY + photoH + 3.5, { align: "center" });
    doc.setTextColor(0, 0, 0);

    // --- 4. Full-width separator line below header ---
    const headerBottom = photoY + photoH + 7; // below photo caption
    doc.setDrawColor(0, 0, 0);
    doc.setLineWidth(0.5);
    doc.line(15, headerBottom, pageWidth - 15, headerBottom);

    yPosition = headerBottom + 8; // content starts here

    // ===== 👤 SECTION 1: PERSONAL INFORMATION (Two-Column Table) =====
    addSectionHeader("1. PERSONAL INFORMATION");

    const personalRows = [
      ["Full Name", formData.fullName || "-", "Gender", formData.gender || "-"],
      ["Guardian Name", formData.guardianName || "-", "DOB", formData.dob || "-"],
      ["Email", formData.email || "-", "Mobile", formData.mobile || "-"],
      ["Category", formData.category || "-", "Nationality", formData.nationality || "-"],
      ["Address", formData.permanentAddress || "-", "", ""]
    ];

    autoTable(doc, {
      startY: yPosition,
      body: personalRows,
      theme: 'plain',
      styles: { fontSize: 10, cellPadding: 3 },
      columnStyles: {
        0: { fontStyle: 'bold', cellWidth: 35 },
        1: { cellWidth: 55 },
        2: { fontStyle: 'bold', cellWidth: 35 },
        3: { cellWidth: 55 }
      },
      margin: { left: 15, right: 45 } // Leave space for photo
    });
    yPosition = doc.lastAutoTable.finalY + 12;

    // ===== 🎓 SECTION 2: ACADEMIC QUALIFICATIONS =====
    addSectionHeader("2. ACADEMIC QUALIFICATIONS");
    autoTable(doc, {
      startY: yPosition,
      head: [["Degree", "Board / University", "Passing Year", "Result / CGPA"]],
      body: academics.map(a => [a.degree || "-", a.univ || "-", a.yearOfPassing || "-", a.result || "-"]),
      theme: 'grid',
      headStyles: { fillGray: 240, textColor: 0, fontStyle: 'bold' },
      styles: { fontSize: 9 }
    });
    yPosition = doc.lastAutoTable.finalY + 6;

    // --- PhD Specifics ---
    doc.setFont("helvetica", "bold");
    doc.setFontSize(10);
    doc.text(`PhD Status: ${formData.phdStatus || "N/A"}`, 15, yPosition);
    yPosition += 5;
    if (formData.phdStatus === 'Awarded') {
      doc.setFont("helvetica", "normal");
      doc.setFontSize(9);
      doc.text(`Thesis Title: ${formData.phdTitle || "N/A"}`, 15, yPosition);
      yPosition += 5;
      doc.text(`University: ${formData.phdUniv || "N/A"} | Viva Date: ${formData.phdVivaDate || "N/A"}`, 15, yPosition);
      yPosition += 8;
    } else {
      yPosition += 4;
    }

    // ===== 💼 SECTION 3: EMPLOYMENT HISTORY =====
    yPosition += 4;
    if (yPosition > pageHeight - 40) { doc.addPage(); yPosition = 20; }
    addSectionHeader("3. EMPLOYMENT HISTORY");
    autoTable(doc, {
      startY: yPosition,
      head: [["Organization", "Designation", "From Date", "To Date"]],
      body: employment.map(e => [e.org || "-", e.post || "-", e.from || "-", e.to || "-"]),
      theme: 'grid',
      headStyles: { fillGray: 240, textColor: 0, fontStyle: 'bold' },
      styles: { fontSize: 9 }
    });
    yPosition = doc.lastAutoTable.finalY + 12;

    // ===== 📚 SECTION 4: PUBLICATIONS =====
    if (yPosition > pageHeight - 60) { doc.addPage(); yPosition = 20; }
    addSectionHeader("4. PUBLICATIONS");
    autoTable(doc, {
      startY: yPosition,
      head: [["Title of Paper", "Journal / Conference", "Year"]],
      body: publications.map(p => [p.title || "-", p.journal || "-", p.year || "-"]),
      theme: 'grid',
      headStyles: { fillGray: 240, textColor: 0, fontStyle: 'bold' },
      styles: { fontSize: 9 }
    });
    yPosition = doc.lastAutoTable.finalY + 12;

    // ===== 🔬 SECTION 5: RESEARCH & TEACHING STATEMENTS =====
    if (yPosition > pageHeight - 100) { doc.addPage(); yPosition = 20; }
    addSectionHeader("5. RESEARCH & TEACHING STATEMENTS");

    const addStatement = (label, text) => {
      doc.setFont("helvetica", "bold");
      doc.setFontSize(10);
      doc.text(label, 15, yPosition);
      yPosition += 5;
      doc.setFont("helvetica", "normal");
      doc.setFontSize(9);
      const splitText = doc.splitTextToSize(text || "Not provided.", 180);
      doc.text(splitText, 15, yPosition);
      yPosition += (splitText.length * 4) + 6;

      if (yPosition > pageHeight - 30) { doc.addPage(); yPosition = 20; }
    };

    addStatement("Specialization:", formData.specialization);
    addStatement("Research Interests:", formData.researchInterests);
    addStatement("Teaching Statement:", formData.teachingStatement);
    addStatement("Research Statement:", formData.researchStatement);
    addStatement("Suitability Statement:", formData.suitabilityStatement);

    // ===== 👥 SECTION 6: REFEREES =====
    if (formData.needsReferees === 'Yes') {
      if (yPosition > pageHeight - 60) { doc.addPage(); yPosition = 20; }
      addSectionHeader("6. PROFESSIONAL REFEREES");
      autoTable(doc, {
        startY: yPosition,
        head: [["Name", "Designation", "Organization", "Contact Email / Phone"]],
        body: referees.filter(r => r.name || r.email).map(r => [
          r.name || "-",
          r.designation || "-",
          r.org || "-",
          `${r.email || "-"} / ${r.phone || "-"}`
        ]),
        theme: 'grid',
        headStyles: { fillGray: 240, textColor: 0, fontStyle: 'bold' },
        styles: { fontSize: 9 }
      });
      yPosition = doc.lastAutoTable.finalY + 12;
    }

    // ===== ✍️ DECLARATION SECTION =====
    if (yPosition > pageHeight - 50) { doc.addPage(); yPosition = 20; }
    yPosition += 5;
    doc.setFont("helvetica", "bold");
    doc.setFontSize(11);
    doc.text("DECLARATION", 15, yPosition);
    yPosition += 7;
    doc.setFont("helvetica", "normal");
    doc.setFontSize(10);
    const declText = "I hereby declare that the information furnished above is true and correct to the best of my knowledge and belief. I understand that if any information is found false, my candidature is liable to be cancelled.";
    doc.text(doc.splitTextToSize(declText, 180), 15, yPosition);

    yPosition += 25;
    if (yPosition > pageHeight - 20) { doc.addPage(); yPosition = 30; }
    doc.text("Date: ____________________", 15, yPosition);
    doc.text("(Signature of Applicant)", pageWidth - 20, yPosition, { align: "right" });

    yPosition += 15;
    doc.text("Place: ___________________", 15, yPosition);
    doc.text("Official Seal & Signature", pageWidth - 20, yPosition, { align: "right" });

    // ===== 🕒 FOOTER =====
    const totalPages = doc.internal.getNumberOfPages();
    for (let i = 1; i <= totalPages; i++) {
      doc.setPage(i);
      doc.setFontSize(8);
      doc.setTextColor(150);
      doc.text(`Generated on: ${new Date().toLocaleString()}  |  Page ${i} of ${totalPages}`, pageWidth / 2, pageHeight - 10, { align: "center" });
    }

    doc.save(`${formData.fullName || "Faculty"}_Application_2026.pdf`);
  };



  const renderStep = () => {
    const props = {
      formData, handleInput, setFormData,
      academics, setAcademics,
      publications, setPublications,
      research, setResearch,
      employment, setEmployment,
      referees, setReferees,
      setCurrentStep, setView, downloadPDF,
      isSubmitted, syncWithDB,
      COUNTRY_DATA,
      // Integrated correction props
      corrections: corrections,               // flat { fieldKey: remark } — covers ALL sections
      verification: verification || {},
      isCorrectionMode: formData.status === 'need_correction',
      isReadOnly: isSubmitted || ['pending', 'approved', 'rejected'].includes(formData.status),
      errors: (showValidation || formData.status === 'need_correction') ? errors : {},
      setErrors
    };

    switch (currentStep) {
      case 0: return <PersonalDetails {...props} onFileUpload={handleFileUpload} />;
      case 1: return <AcademicRecord {...props} />;
      case 2: return <Publications {...props} />;
      case 3: return <Employment {...props} />;
      case 4: return <Research {...props} />;
      case 5: return <Referees {...props} />;
      case 6: return <Documents {...props} onFileUpload={handleFileUpload} />;
      case 7: return <ReviewSubmit {...props} corrections={corrections} onEdit={() => setCurrentStep(0)} />; // Pass onEdit
      default: return null;
    }
  };

  if (loading) return (
    <div className="d-flex flex-column justify-content-center align-items-center vh-100">
      <div className="spinner-border text-primary" role="status"></div>
      <p className="mt-3 fw-bold text-secondary">Connecting to Recruitment Database (Port 8000)...</p>
    </div>
  );

  if (!userRole) return (
    <Login
      onLogin={(serverRole) => {
        resetAppState(); // ✅ CLEAR ANY OLD DATA BEFORE LOGIN
        setUserRole(serverRole);
        sessionStorage.setItem('userRole', serverRole); // ✅ FIX: PERSIST SESSION
        setMustReset(sessionStorage.getItem('mustReset') === 'true');
        setUserEmail(sessionStorage.getItem('userEmail'));
        // Land both admin and faculty on their respective dashboards after login
        setView('dashboard');
      }}
    />
  );

  if (mustReset) return (
    <ForcedPasswordReset
      email={userEmail}
      onComplete={() => {
        setMustReset(false);
        localStorage.setItem('mustReset', 'false');
        // After password reset, ensure they land on the form if they are faculty
        if (userRole === 'user') setView('form');
      }}
    />
  );

  if (userRole === 'admin') return <AdminDashboard allApplications={allApplications} onLogout={handleLogout} />;

  const completedStepsCount = steps.filter((step, idx) => idx < steps.length - 1 && isSectionComplete(step)).length;
  const actualCompletionPercent = Math.round((completedStepsCount / (steps.length - 1)) * 100);
  const stepCompletionStatuses = steps.map(isSectionComplete);

  return (
    <div className="container-fluid p-0">
      <div className="row g-0">
        {/* Sidebar */}
        <div className="col-md-3 sidebar shadow min-vh-100">
          <div className="px-4 py-5 d-flex align-items-center gap-3">
            <div className="bg-white p-2 rounded-circle d-flex align-items-center justify-content-center shadow-sm" style={{ width: '45px', height: '45px' }}>
              <FaUniversity className="text-primary" size={24} />
            </div>
            <div>
              <h5 className="fw-bold text-white mb-0">FACULTY PORTAL</h5>
              <small className="text-warning text-uppercase fw-semibold" style={{ fontSize: '0.7rem' }}>Recruitment 2026</small>
            </div>
          </div>
          <ul className="step-menu mt-2">
            <li className={view === 'dashboard' ? 'active' : ''} onClick={() => setView('dashboard')}>
              <FaHome className="me-3" size={18} /> <span>Dashboard</span>
            </li>
            <li className={view === 'track' ? 'active' : ''} onClick={() => setView('track')}>
              <FaSearch className="me-3" size={18} /> <span>Track Application</span>
            </li>
            <div className="sidebar-label px-4 mt-4 mb-2 text-uppercase text-white-50 fw-bold" style={{ fontSize: '0.7rem' }}>Application Progress</div>
            {/* Map each step name → field prefixes that belong to it */}
            {(() => {
              const stepFieldPrefixes = {
                "Personal Information": ['fullName', 'guardianName', 'email', 'mobile', 'gender', 'category', 'isDisabled', 'nationality', 'dob', 'maritalStatus', 'currentAddress', 'permanentAddress', 'idNumber', 'phdTitle', 'phdUniv', 'phdVivaDate', 'phdStatus', 'profilePhoto'],
                "Academic Qualifications": ['academics_', 'academic_', 'phdStatus', 'phdTitle', 'phdUniv', 'phdVivaDate'],
                "Publications": ['publications_', 'publication_', 'publication_all'],
                "Employment History": ['employment_', 'employment_all'],
                "Research & Projects": ['research_', 'research_all', 'specialization', 'researchInterests', 'teachingStatement', 'researchStatement', 'suitabilityStatement'],
                "Referees": ['referees_', 'referee_', 'referees_all'],
                "Documents": ['cv', 'tenthMarksheet', 'twelfthMarksheet', 'ugDegree', 'pgDegree', 'phdDegree', 'idProof', 'documents_all'],
                "Final Review": [],
              };

              return steps.map((step, idx) => {
                const prefixes = stepFieldPrefixes[step] || [];
                const corrKeys = Object.keys(corrections);
                const hasCorrection = corrKeys.some(k =>
                  prefixes.some(p => k === p || k.startsWith(p))
                );
                const isComplete = isSectionComplete(step);

                return (
                  <li key={idx} className={`${currentStep === idx && view === 'form' ? 'active' : ''} d-flex align-items-center justify-content-between`} onClick={() => { setView('form'); setCurrentStep(idx); }}>
                    <div className="d-flex align-items-center">
                      <span className="me-3">{stepIcons[idx]}</span>
                      <span style={{ fontSize: '0.95rem' }}>{step}</span>
                    </div>
                    {hasCorrection && (
                      <span
                        title="Correction required by admin"
                        style={{
                          width: 10, height: 10, borderRadius: '50%',
                          backgroundColor: '#ef4444',
                          display: 'inline-block',
                          flexShrink: 0,
                          boxShadow: '0 0 0 2px rgba(239,68,68,0.35)',
                          animation: 'pulse-red 1.5s infinite'
                        }}
                      />
                    )}
                  </li>
                );
              });
            })()}
            <hr className="sidebar-divider mx-4 opacity-25 mt-4" />
            <li className="text-info mt-2" style={{ cursor: 'pointer' }} onClick={() => downloadPDF()}
            ><FaFileDownload className="me-3" size={18} /> <span>Download Acknowledgement PDF</span></li>
            <li className="text-danger-custom mt-auto mb-4" style={{ cursor: 'pointer' }} onClick={handleLogout}><FaSignOutAlt className="me-3" size={18} /> <span>Sign Out</span></li>
          </ul>
        </div>

        {/* Main Content */}
        <div className="col-md-9 bg-light p-4 overflow-auto" style={{ maxHeight: '100vh' }}>
          {view === 'dashboard' ? (
            <Dashboard
              {...{
                formData,
                academics,
                publications,
                employment,
                referees,
                currentStep,
                steps,
                setView,
                completionPercent: actualCompletionPercent,
                completedStepsCount,
                stepCompletionStatuses,
                downloadPDF,
                isSubmitted,
                status: formData.status,
                applicantRemark: formData.applicant_remark
              }}
            />

          ) : view === 'track' ? (
            <TrackApplication
              status={formData.status}
              isSubmitted={isSubmitted}
              applicantRemark={formData.applicant_remark}
            />
          ) : (
            <div className="col-lg-11 mx-auto">
              {/* Integrated Status Banner */}
              <div className={`alert rounded-3 mb-4 shadow-sm py-3 px-4 d-flex align-items-center justify-content-between
                ${formData.status === 'approved' ? 'alert-success border-success text-success-emphasis' :
                  formData.status === 'rejected' ? 'alert-danger border-danger text-danger-emphasis' :
                    formData.status === 'need_correction' ? 'alert-warning border-warning text-warning-emphasis' :
                      formData.status === 'pending' ? 'alert-info border-info text-info-emphasis' :
                        'bg-white border text-secondary'}`}
              >
                <div className="d-flex align-items-center gap-3">
                  {formData.status === 'approved' && <FaCheckCircle className="fs-4" />}
                  {formData.status === 'rejected' && <FaExclamationCircle className="fs-4" />}
                  {formData.status === 'need_correction' && <FaExclamationCircle className="fs-4 text-warning" />}
                  {formData.status === 'pending' && <FaCheckCircle className="fs-4" />}

                  <div>
                    <strong className="text-uppercase">{formData.status?.replace('_', ' ') || 'Draft'}</strong>
                    <div className="small opacity-75">
                      {formData.status === 'approved' && "Your application has been selected for next round."}
                      {formData.status === 'rejected' && `Application not shortlisted. ${formData.admin_note || ''}`}
                      {formData.status === 'need_correction' && "Please address the highlighted corrections in the form below."}
                      {formData.status === 'pending' && "Awaiting review by recruitment committee. Corrections have been submitted."}
                      {(!formData.status || formData.status === 'draft') && "Please complete all sections and submit."}
                    </div>
                  </div>
                </div>
              </div>


              <div className="d-flex justify-content-between align-items-center mb-4">
                <button className="btn btn-outline-secondary px-4 shadow-sm" disabled={currentStep === 0} onClick={() => setCurrentStep(prev => prev - 1)}>
                  <FaArrowLeft className="me-2" /> Previous
                </button>
                <div className="text-center">
                  <h4 className="fw-bold mb-0">{steps[currentStep]}</h4>
                  <small className="text-muted">Step {currentStep + 1} of {steps.length}</small>
                </div>
                <button
                  className="btn btn-primary px-4 shadow-sm"
                  disabled={currentStep === steps.length - 1}
                  onClick={async () => {
                    const valid = validateCurrentStep();
                    setShowValidation(true);
                    if (!valid) {
                      // Recalculate errors locally to find the first one immediately
                      const stepName = steps[currentStep];
                      const sectionPrefixMap = {
                        "Personal Information": ['fullName', 'guardianName', 'mobile', 'dob', 'gender', 'maritalStatus', 'nationality', 'category', 'isDisabled', 'idNumber', 'currentAddress', 'permanentAddress', 'profilePhoto'],
                        "Academic Qualifications": ['phdStatus', 'phdTitle', 'phdUniv', 'phdVivaDate', 'academics_'],
                        "Employment History": ['employment_'],
                        "Publications": ['publications_'],
                        "Research & Projects": ['specialization', 'researchInterests', 'teachingStatement', 'researchStatement', 'suitabilityStatement', 'research_'],
                        "Referees": ['referees_'],
                        "Documents": ['profilePhoto', 'cv', 'tenthMarksheet', 'twelfthMarksheet', 'ugDegree', 'pgDegree', 'phdDegree']
                      };

                      // Find the first field that has an error
                      const targetFields = sectionPrefixMap[stepName] || [];
                      let firstErrorField = null;

                      if (stepName === "Personal Information") {
                        firstErrorField = ['fullName', 'guardianName', 'mobile', 'dob', 'gender', 'maritalStatus', 'nationality', 'category', 'isDisabled', 'idNumber', 'currentAddress', 'permanentAddress', 'profilePhoto'].find(f => !formData[f]);
                      } else if (stepName === "Academic Qualifications") {
                        if (!formData.phdStatus) firstErrorField = 'phdStatus';
                        else if (formData.phdStatus === 'Awarded' && !formData.phdTitle) firstErrorField = 'phdTitle';
                        else if (!academics[0]?.degree) firstErrorField = 'academics_0_degree';
                      } else if (stepName === "Employment History") {
                        const errIdx = employment.findIndex(e => e.org && Object.values(e).some(v => !v));
                        if (errIdx !== -1) firstErrorField = `employment_${errIdx}_org`;
                      } else if (stepName === "Publications") {
                        const errIdx = publications.findIndex(p => p.title && Object.values(p).some(v => !v));
                        if (errIdx !== -1) firstErrorField = `publications_${errIdx}_title`;
                      } else if (stepName === "Research & Projects") {
                        firstErrorField = ['specialization', 'researchInterests', 'teachingStatement', 'researchStatement', 'suitabilityStatement'].find(f => !formData[f]);
                        if (!firstErrorField && research[0]?.title && Object.values(research[0]).some(v => !v)) firstErrorField = 'research_0_title';
                      } else if (stepName === "Referees") {
                        if (formData.needsReferees === 'Yes') {
                          const refIdx = referees.findIndex(r => (r.name || r.email) && Object.values(r).some(v => !v));
                          if (refIdx !== -1) firstErrorField = `referees_${refIdx}_name`;
                          else if (!referees[0].name) firstErrorField = 'referees_0_name';
                        }
                      } else if (stepName === "Documents") {
                        const docs = ['profilePhoto', 'cv', 'tenthMarksheet', 'twelfthMarksheet', 'ugDegree', 'pgDegree', 'idProof'];
                        if (formData.phdStatus === 'Awarded') docs.push('phdDegree');
                        firstErrorField = docs.find(d => !formData[d]);
                      }

                      const element = document.getElementsByName(firstErrorField)[0] || document.getElementById(firstErrorField);
                      if (element) {
                        element.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        setTimeout(() => element.focus(), 500);
                      }
                      return;
                    }

                    const ok = await syncWithDB();
                    if (ok) setCurrentStep(prev => prev + 1);
                  }}
                >
                  Next <FaArrowRight className="ms-2" />
                </button>
              </div>

              <div className="card shadow-sm border-0 mb-4 rounded-4 overflow-hidden">
                <div className="card-body p-4 p-md-5">
                  <div className="progress mb-5" style={{ height: "6px", backgroundColor: '#e9ecef' }}>
                    <div className="progress-bar bg-primary" style={{ width: `${actualCompletionPercent}%`, borderRadius: '10px' }}></div>
                  </div>

                  <div className="form-content-area animate-fade-in">
                    {renderStep()}
                  </div>

                  {view === 'form' && currentStep !== steps.length - 1 && (
                    <div className="d-flex justify-content-center align-items-center gap-3 mt-5 pt-4 border-top">
                      <button className="btn btn-success px-4 fw-bold rounded-pill" onClick={() => syncWithDB(false)}>
                        <FaSave className="me-2" /> Save Progress
                      </button>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;