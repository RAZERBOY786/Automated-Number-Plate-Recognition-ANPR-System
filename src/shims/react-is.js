export function isFragment(object) {
  return object?.type === Symbol.for('react.fragment')
}
export function isElement(object) {
  return typeof object === 'object' && object !== null && '$$typeof' in object
}
export function isValidElementType() { return false }
export function isContextConsumer() { return false }
export function isContextProvider() { return false }
export function ForwardRef() { return Symbol.for('react.forward_ref') }
export function Memo() { return Symbol.for('react.memo') }
export const isForwardRef = (o) => o?.type === Symbol.for('react.forward_ref') || o?.$$typeof === Symbol.for('react.forward_ref')
export const isMemo = (o) => o?.type === Symbol.for('react.memo') || o?.$$typeof === Symbol.for('react.memo')
export default { isFragment, isElement, isValidElementType, isContextConsumer, isContextProvider, isForwardRef, isMemo }
