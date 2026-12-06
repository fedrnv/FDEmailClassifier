
    #[test]
    fn fdec298_route_fallback_and_guard_failure() {
        #[derive(Clone, Copy)]
        enum Behavior { Model, Fallback, Error }
        struct DiagnosticRoute { first: Behavior, second: Behavior, calls: Vec<u8> }
        impl SharedRoute for DiagnosticRoute {
            fn general(&mut self, first: bool, _: &PreparedEmail, _: Settings, _: &OwnedUsePair,
                after: &mut dyn FnMut() -> Result<OwnedUsePair, RegistryError>, _: &Control)
                -> Result<Outcome, RuntimeError> {
                after().map_err(|_| RuntimeError::Unavailable)?;
                self.calls.push(if first { 1 } else { 2 });
                let behavior = if first { self.first } else { self.second };
                if matches!(behavior, Behavior::Error) { return Err(RuntimeError::ClassificationFailed); }
                let mut classification: Classification = serde_json::from_str(include_str!(
                    "../../../../../schemas/examples/classified.json")).unwrap();
                classification.priority = if first { crate::schema::Priority::Low } else { crate::schema::Priority::Urgent };
                Ok(Outcome { classification, origin: if matches!(behavior, Behavior::Fallback) {
                    Origin::SafeFallback
                } else { Origin::UncalibratedModel }, attempts: 1 })
            }
            fn security(&mut self, _: &PreparedEmail, _: &OwnedUsePair,
                after: &mut dyn FnMut() -> Result<OwnedUsePair, RegistryError>, _: &Control)
                -> Result<(Decision, Decision), RuntimeError> {
                after().map_err(|_| RuntimeError::Unavailable)?;
                self.calls.push(3);
                Ok((Decision::Clear, Decision::Clear))
            }
            fn recheck(&mut self, _: &OwnedUsePair) -> Result<(), RuntimeError> {
                self.calls.push(4);
                Ok(())
            }
        }
        for (first,second,expected) in [
            (Behavior::Model,Behavior::Model,Some(crate::schema::Priority::Urgent)),
            (Behavior::Model,Behavior::Fallback,Some(crate::schema::Priority::Low)),
            (Behavior::Fallback,Behavior::Model,Some(crate::schema::Priority::Urgent)),
            (Behavior::Fallback,Behavior::Fallback,None),
            (Behavior::Error,Behavior::Model,None),
            (Behavior::Model,Behavior::Error,None),
        ] {
            let mut source: ObservationSource = Box::new(|| Ok(pair('d', 150)));
            let mut route = DiagnosticRoute { first, second, calls: Vec::new() };
            let result = classify(&mut route, &mut source, SelectedModelProfile::FULL,
                &email(), Settings::new(1).unwrap(), &control());
            if let Some(priority) = expected {
                let outcome = result.unwrap();
                assert_eq!(outcome.general.priority(), priority);
                assert_eq!(outcome.spam, Decision::Clear);
                assert_eq!(outcome.phishing, Decision::Clear);
                assert_eq!(route.calls, vec![1, 2, 3, 4]);
            } else {
                assert!(matches!(result, Err(RuntimeError::ClassificationFailed)));
                assert!(!route.calls.contains(&3));
                assert!(!route.calls.contains(&4));
            }
        }
    }
