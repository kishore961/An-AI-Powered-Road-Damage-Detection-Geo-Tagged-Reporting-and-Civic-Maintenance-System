import { useState } from 'react';
import { Clock, Info, Mail, MapPin, Phone } from 'lucide-react';
import PublicNavbar from '../../components/layout/PublicNavbar';
import Footer from '../../components/layout/Footer';

export default function ContactPage() {
  const [form, setForm] = useState({ name: '', email: '', subject: '', message: '' });
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = (e) => {
    e.preventDefault();
    setSubmitted(true);
  };

  return (
    <div className="d-flex flex-column min-vh-100">
      <PublicNavbar />

      <section className="py-5" style={{ backgroundColor: 'var(--rc-navy)', color: '#fff' }}>
        <div className="container py-3">
          <span className="rc-hero-badge mb-3">Civic Support</span>
          <h1 className="fw-bold mb-2">Contact RoadCare AI</h1>
          <p className="opacity-75 mb-0" style={{ maxWidth: 620 }}>
            Questions about reporting road hazards, municipal onboarding, or platform access?
          </p>
        </div>
      </section>

      <section className="py-5">
        <div className="container">
          <div className="row g-4">
            <div className="col-lg-5">
              <div className="rc-card p-4 h-100">
                <h5 className="fw-bold mb-4" style={{ color: 'var(--rc-navy)' }}>
                  Municipal Helpdesk
                </h5>
                <div className="d-flex flex-column gap-3 small">
                  <div className="d-flex gap-3 align-items-start">
                    <span className="rc-icon-tile rc-icon-teal"><Mail size={18} /></span>
                    <div>
                      <div className="fw-semibold">Email</div>
                      <div className="text-muted">support@roadcare.local (placeholder)</div>
                    </div>
                  </div>
                  <div className="d-flex gap-3 align-items-start">
                    <span className="rc-icon-tile rc-icon-navy"><Phone size={18} /></span>
                    <div>
                      <div className="fw-semibold">Helpline</div>
                      <div className="text-muted">Configured by city administration</div>
                    </div>
                  </div>
                  <div className="d-flex gap-3 align-items-start">
                    <span className="rc-icon-tile rc-icon-green"><MapPin size={18} /></span>
                    <div>
                      <div className="fw-semibold">Public Works Office</div>
                      <div className="text-muted">Civic Maintenance Division</div>
                    </div>
                  </div>
                  <div className="d-flex gap-3 align-items-start">
                    <span className="rc-icon-tile rc-icon-amber"><Clock size={18} /></span>
                    <div>
                      <div className="fw-semibold">Hours</div>
                      <div className="text-muted">Monday – Friday, 9:00 AM – 6:00 PM</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div className="col-lg-7">
              <div className="rc-card p-4">
                <h5 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
                  Inquiry Form (Preview)
                </h5>
                <div className="alert alert-info d-flex gap-2 align-items-start small rounded-3">
                  <Info size={18} className="flex-shrink-0 mt-1" />
                  <span>
                    Email/ticket delivery for public contact inquiries is not connected to a backend
                    endpoint yet. To submit a real road complaint, register or log in.
                  </span>
                </div>
                {submitted ? (
                  <div className="alert alert-success rounded-3 small mb-0">
                    Thank you, <strong>{form.name}</strong>. Your draft inquiry was validated locally
                    in this preview form (no message was sent to a server yet).
                  </div>
                ) : (
                  <form onSubmit={handleSubmit} className="row g-3">
                    <div className="col-md-6">
                      <label className="form-label small fw-semibold">Full Name</label>
                      <input
                        type="text"
                        required
                        className="form-control"
                        value={form.name}
                        onChange={(e) => setForm({ ...form, name: e.target.value })}
                      />
                    </div>
                    <div className="col-md-6">
                      <label className="form-label small fw-semibold">Email Address</label>
                      <input
                        type="email"
                        required
                        className="form-control"
                        value={form.email}
                        onChange={(e) => setForm({ ...form, email: e.target.value })}
                      />
                    </div>
                    <div className="col-12">
                      <label className="form-label small fw-semibold">Subject</label>
                      <input
                        type="text"
                        required
                        className="form-control"
                        value={form.subject}
                        onChange={(e) => setForm({ ...form, subject: e.target.value })}
                      />
                    </div>
                    <div className="col-12">
                      <label className="form-label small fw-semibold">Message</label>
                      <textarea
                        rows="4"
                        required
                        className="form-control"
                        value={form.message}
                        onChange={(e) => setForm({ ...form, message: e.target.value })}
                      />
                    </div>
                    <div className="col-12">
                      <button type="submit" className="btn btn-rc-primary">
                        Validate Inquiry Form
                      </button>
                    </div>
                  </form>
                )}
              </div>
            </div>
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
}
