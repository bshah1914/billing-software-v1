import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import useAuthStore from './store/authStore';
import Layout from './components/layout/Layout';
import Login from './pages/Login';
import Signup from './pages/Signup';
import Dashboard from './pages/Dashboard';
import Invoices from './pages/Invoices';
import InvoiceForm from './pages/InvoiceForm';
import InvoiceDetail from './pages/InvoiceDetail';
import Clients from './pages/Clients';
import ClientForm from './pages/ClientForm';
import Products from './pages/Products';
import Payments from './pages/Payments';
import Reports from './pages/Reports';
import AIAssistant from './pages/AIAssistant';
import Settings from './pages/Settings';
import Quotations from './pages/Quotations';
import QuotationForm from './pages/QuotationForm';
import CreditNotes from './pages/CreditNotes';
import CreditNoteForm from './pages/CreditNoteForm';
import ProformaInvoices from './pages/ProformaInvoices';
import ProformaForm from './pages/ProformaForm';
import PurchaseOrders from './pages/PurchaseOrders';
import PurchaseOrderForm from './pages/PurchaseOrderForm';
import DeliveryChallans from './pages/DeliveryChallans';
import DeliveryChallanForm from './pages/DeliveryChallanForm';
import Expenses from './pages/Expenses';
import Leads from './pages/Leads';
import Inventory from './pages/Inventory';

class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    this.setState({ errorInfo });
    console.error('App Error:', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: '40px', fontFamily: 'monospace', maxWidth: '800px', margin: '0 auto' }}>
          <h1 style={{ color: '#e53e3e', fontSize: '24px' }}>Something went wrong</h1>
          <pre style={{ background: '#fff5f5', padding: '20px', borderRadius: '8px', overflow: 'auto', marginTop: '16px', fontSize: '14px', border: '1px solid #fed7d7' }}>
            {this.state.error && this.state.error.toString()}
            {this.state.errorInfo && this.state.errorInfo.componentStack}
          </pre>
          <button
            onClick={() => { this.setState({ hasError: false }); window.location.href = '/login'; }}
            style={{ marginTop: '16px', padding: '8px 16px', background: '#4f46e5', color: 'white', border: 'none', borderRadius: '6px', cursor: 'pointer' }}
          >
            Go to Login
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

function ProtectedRoute({ children }) {
  const { isAuthenticated } = useAuthStore();
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  return children;
}

function PublicRoute({ children }) {
  const { isAuthenticated } = useAuthStore();
  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }
  return children;
}

export default function App() {
  return (
    <ErrorBoundary>
      <Routes>
        <Route
          path="/login"
          element={
            <PublicRoute>
              <Login />
            </PublicRoute>
          }
        />
        <Route
          path="/signup"
          element={
            <PublicRoute>
              <Signup />
            </PublicRoute>
          }
        />

        <Route
          element={
            <ProtectedRoute>
              <Layout />
            </ProtectedRoute>
          }
        >
          <Route path="/" element={<Dashboard />} />
          <Route path="/invoices" element={<Invoices />} />
          <Route path="/invoices/new" element={<InvoiceForm />} />
          <Route path="/invoices/:id" element={<InvoiceDetail />} />
          <Route path="/invoices/:id/edit" element={<InvoiceForm />} />
          <Route path="/clients" element={<Clients />} />
          <Route path="/clients/new" element={<ClientForm />} />
          <Route path="/clients/:id/edit" element={<ClientForm />} />
          <Route path="/quotations" element={<Quotations />} />
          <Route path="/quotations/new" element={<QuotationForm />} />
          <Route path="/quotations/:id/edit" element={<QuotationForm />} />
          <Route path="/credit-notes" element={<CreditNotes />} />
          <Route path="/credit-notes/new" element={<CreditNoteForm />} />
          <Route path="/credit-notes/:id/edit" element={<CreditNoteForm />} />
          <Route path="/proforma-invoices" element={<ProformaInvoices />} />
          <Route path="/proforma-invoices/new" element={<ProformaForm />} />
          <Route path="/proforma-invoices/:id/edit" element={<ProformaForm />} />
          <Route path="/purchase-orders" element={<PurchaseOrders />} />
          <Route path="/purchase-orders/new" element={<PurchaseOrderForm />} />
          <Route path="/purchase-orders/:id/edit" element={<PurchaseOrderForm />} />
          <Route path="/delivery-challans" element={<DeliveryChallans />} />
          <Route path="/delivery-challans/new" element={<DeliveryChallanForm />} />
          <Route path="/delivery-challans/:id/edit" element={<DeliveryChallanForm />} />
          <Route path="/expenses" element={<Expenses />} />
          <Route path="/leads" element={<Leads />} />
          <Route path="/inventory" element={<Inventory />} />
          <Route path="/products" element={<Products />} />
          <Route path="/payments" element={<Payments />} />
          <Route path="/reports" element={<Reports />} />
          <Route path="/ai" element={<AIAssistant />} />
          <Route path="/settings" element={<Settings />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </ErrorBoundary>
  );
}
